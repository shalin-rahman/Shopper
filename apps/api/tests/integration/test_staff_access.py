"""Staff changes apply to the next request, and the change log names who made a change."""

from __future__ import annotations

import asyncio
import os
from pathlib import Path
from uuid import uuid4

import jwt
import pytest

from conftest import SUPERUSER_NAME, SUPERUSER_PASSWORD
from core.config import clear_settings_cache
from tests.integration.seed import drop_tenant, seed_demo
from tests.integration.test_pos_e2e import _migrate_dsn, live_settings  # noqa: F401
from tests.integration.test_sale_integrity import _product, shop  # noqa: F401

pytestmark = pytest.mark.skipif(
    not (
        os.getenv("INTEGRATION_TEST") == "1"
        and os.getenv("MIGRATE_DATABASE_URL")
        and os.getenv("DATABASE_URL")
    ),
    reason="Set INTEGRATION_TEST=1, MIGRATE_DATABASE_URL and DATABASE_URL to run the staff checks",
)

PASSWORD = "password-first"
OWNER = {"username": SUPERUSER_NAME, "password": SUPERUSER_PASSWORD}


async def _login(client, username, password=PASSWORD):
    return await client.post(
        "/v1/tenant/auth/login",
        json={"username": username, "password": password},
        headers={"Authorization": ""},
    )


def _auth(login):
    assert login.status_code == 200, login.text
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


async def _staff(client, role):
    username = f"{role}-{uuid4().hex[:6]}"
    made = await client.post(
        "/v1/tenant/staff", json={"username": username, "password": PASSWORD, "role": role}
    )
    assert made.status_code == 201, made.text
    return made.json()["id"], username, _auth(await _login(client, username))


async def _change(client, staff_id, headers=None, **body):
    return await client.patch(f"/v1/tenant/staff/{staff_id}", json=body, headers=headers)


async def _status(client, headers, path="/v1/tenant/products"):
    return (await client.get(path, headers=headers)).status_code


def _uid(headers):
    return jwt.decode(headers["Authorization"][7:], options={"verify_signature": False})["uid"]


@pytest.mark.asyncio
async def test_disabled_staff_are_out_at_once_and_stay_out(shop):  # noqa: F811
    client, _db, _tenant = shop
    staff_id, username, auth = await _staff(client, "cashier")
    assert await _status(client, auth) == 200

    assert (await _change(client, staff_id, is_active=False)).status_code == 200
    assert await _status(client, auth) == 401
    assert (await _login(client, username)).status_code == 401

    # Enabling the account does not revive the old session.
    assert (await _change(client, staff_id, is_active=True)).status_code == 200
    assert await _status(client, auth) == 401
    assert await _status(client, _auth(await _login(client, username))) == 200


@pytest.mark.asyncio
async def test_demoted_manager_loses_manager_routes_at_once(shop):  # noqa: F811
    client, _db, _tenant = shop
    staff_id, _username, auth = await _staff(client, "manager")
    path = "/v1/tenant/reports/stock-valuation"
    assert await _status(client, auth, path) == 200
    assert (await _change(client, staff_id, role="cashier")).status_code == 200
    assert await _status(client, auth, path) == 403
    assert await _status(client, auth) == 200


@pytest.mark.asyncio
async def test_password_reset_ends_older_sessions(shop):  # noqa: F811
    client, _db, _tenant = shop
    staff_id, username, auth = await _staff(client, "cashier")
    reset = await _change(client, staff_id, password="password-second")
    assert reset.status_code == 200, reset.text
    assert "password" not in reset.text
    assert await _status(client, auth) == 401
    assert (await _login(client, username)).status_code == 401
    # In the same second as the reset: the new session must still work.
    assert await _status(client, _auth(await _login(client, username, "password-second"))) == 200


@pytest.mark.asyncio
async def test_a_reset_to_a_weak_password_is_refused(shop):  # noqa: F811
    client, _db, _tenant = shop
    staff_id, username, auth = await _staff(client, "cashier")
    for weak in ("password123", username.upper()):
        assert (await _change(client, staff_id, password=weak)).status_code == 422
    assert await _status(client, auth) == 200


@pytest.mark.asyncio
async def test_a_sign_in_during_a_reset_does_not_outlive_it(shop):  # noqa: F811
    client, _db, _tenant = shop
    staff_id, username, _auth_first = await _staff(client, "cashier")
    logins, reset = await asyncio.gather(
        asyncio.gather(*(_login(client, username) for _ in range(4))),
        _change(client, staff_id, password="password-second"),
    )
    assert reset.status_code == 200, reset.text
    for login in logins:
        if login.status_code == 200:
            assert await _status(client, _auth(login)) == 401


@pytest.mark.asyncio
async def test_the_last_active_admin_stays(shop):  # noqa: F811
    client, db, tenant = shop
    # The platform owner signed in, so the shop has a second admin row that does not count.
    owner = _auth(await _login(client, **OWNER))
    assert await _status(client, owner, "/v1/tenant/staff") == 200
    first = await db.fetchval(
        "SELECT id FROM tenant_data.staff WHERE tenant_id = $1 AND username = 'admin'", tenant
    )
    for headers in (None, owner):
        assert (await _change(client, first, headers, is_active=False)).status_code == 409
        assert (await _change(client, first, headers, role="manager")).status_code == 409
    assert (await _change(client, first, full_name="Still here")).status_code == 200

    # Two admins removing each other at once: one of them stays.
    second, _username, second_auth = await _staff(client, "admin")
    results = await asyncio.gather(
        _change(client, second, role="cashier"),
        _change(client, first, second_auth, role="cashier"),
    )
    assert sorted(r.status_code for r in results)[0] == 200
    left = await db.fetchval(
        "SELECT count(*) FROM tenant_data.staff WHERE tenant_id = $1 AND role = 'admin' "
        "AND is_active AND username <> 'testowner'",
        tenant,
    )
    assert left == 1


@pytest.mark.asyncio
async def test_a_token_of_another_shop_is_403(shop):  # noqa: F811
    client, _db, _tenant = shop
    dsn = _migrate_dsn()
    other = await seed_demo(dsn)
    try:
        host = {"Host": f"{other['subdomain']}.localhost"}
        assert await _status(client, host) == 403
    finally:
        await drop_tenant(dsn, other["tenant_id"])


@pytest.mark.asyncio
async def test_staff_token_lasts_one_shop_day(shop):  # noqa: F811
    client, _db, _tenant = shop
    claims = jwt.decode(
        client.headers["Authorization"][7:], options={"verify_signature": False}
    )
    assert claims["exp"] - claims["iat"] == pytest.approx(12 * 3600, abs=5)


@pytest.mark.asyncio
async def test_change_log_names_the_staff_member(shop):  # noqa: F811
    client, db, tenant = shop
    product_id = await _product(client)
    _staff_id, _username, manager = await _staff(client, "manager")
    changed = await client.patch(
        f"/v1/tenant/products/{product_id}", json={"sell_price": "95.00"}, headers=manager
    )
    assert changed.status_code == 200, changed.text

    async def last_name():
        return await db.fetchval(
            "SELECT changed_by FROM tenant_data.audit_log WHERE tenant_id = $1 "
            "AND table_name = 'tenant_data.products' ORDER BY changed_at DESC LIMIT 1",
            tenant,
        )

    assert await last_name() == _uid(manager)

    # Without a staff member, on the same pool (as a gateway callback does): "system".
    from starlette.requests import Request

    from core.tenant_context import tenant_transaction
    from main import app

    for _ in range(12):
        request = Request({"type": "http", "app": app, "headers": [], "state": {}})
        async with tenant_transaction(request, tenant) as conn:
            await conn.execute(
                "UPDATE tenant_data.products SET updated_at = now() WHERE id = $1::uuid", product_id
            )
        assert await last_name() == "system"


@pytest.fixture
def changed_limits(live_settings, monkeypatch):  # noqa: F811
    monkeypatch.setenv("STAFF_SESSION_HOURS", "2")
    monkeypatch.setenv("DB_POOL_SIZE", "2")
    clear_settings_cache()


async def test_a_session_ends_after_the_set_hours_and_a_small_pool_serves(changed_limits, shop):  # noqa: F811
    client, _, _ = shop
    _, _, headers = await _staff(client, "manager")
    token = headers["Authorization"].split()[1]
    claims = jwt.decode(token, options={"verify_signature": False})
    assert abs(claims["exp"] - claims["iat"] - 2 * 3600) < 60

    from main import app

    assert app.state.db_pool.get_max_size() == 2
    answers = await asyncio.gather(*(_status(client, headers) for _ in range(20)))
    assert answers == [200] * 20


async def _rows(db, tenant):
    return {
        r["username"]: (r["is_platform_owner"], r["is_active"])
        for r in await db.fetch(
            "SELECT username, is_platform_owner, is_active FROM tenant_data.staff WHERE tenant_id = $1",
            tenant,
        )
    }


async def test_the_old_owner_name_is_out_after_a_change(shop, monkeypatch):  # noqa: F811
    client, db, tenant = shop
    old = _auth(await _login(client, **OWNER))
    made = await client.post(
        "/v1/tenant/staff",
        json={"username": "lookalike", "password": PASSWORD, "role": "admin",
              "full_name": "Platform Super User"},
    )
    assert made.status_code == 201, made.text

    monkeypatch.setenv("SUPERUSER_USERNAME", "newowner")
    clear_settings_cache()
    # Refused before the new name has signed in here, and after.
    assert (await _login(client, **OWNER)).status_code == 401
    new = _auth(await _login(client, "newowner", SUPERUSER_PASSWORD))
    assert (await _login(client, **OWNER)).status_code == 401
    assert await _status(client, old) == 401
    assert await _status(client, new) == 200
    assert (await _login(client, "lookalike")).status_code == 200
    rows = await _rows(db, tenant)
    assert rows[SUPERUSER_NAME] == (True, False)
    assert rows["newowner"] == (True, True)
    assert rows["lookalike"] == (False, True)


async def test_the_migration_marks_only_rows_no_staff_member_made(shop):  # noqa: F811
    client, db, tenant = shop
    made = await client.post(
        "/v1/tenant/staff",
        json={"username": "typed", "password": PASSWORD, "role": "admin",
              "full_name": "Platform Super User"},
    )
    assert made.status_code == 201, made.text
    await db.execute(
        "INSERT INTO tenant_data.staff (tenant_id, username, password_hash, full_name, role)"
        " VALUES ($1, 'formerowner', 'x', 'Platform Super User', 'admin')",
        tenant,
    )
    sql = (Path(__file__).resolve().parents[4] / "database" / "migrations" / "079_owner_staff.sql")
    await db.execute(sql.read_text(encoding="utf-8"))
    rows = await _rows(db, tenant)
    assert rows["formerowner"][0] is True
    assert rows["typed"][0] is False
