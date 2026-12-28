"""The change log screen: who changed what, with no password or gateway secret in it (U12)."""

from __future__ import annotations

import os
from uuid import uuid4

import pytest

from tests.integration.seed import drop_tenant, seed_demo
from tests.integration.test_pos_e2e import _migrate_dsn, live_settings  # noqa: F401
from tests.integration.test_sale_integrity import _product, _sell, _order, shop  # noqa: F401
from tests.integration.test_staff_access import _staff, _uid

pytestmark = pytest.mark.skipif(
    not (
        os.getenv("INTEGRATION_TEST") == "1"
        and os.getenv("MIGRATE_DATABASE_URL")
        and os.getenv("DATABASE_URL")
    ),
    reason="Set INTEGRATION_TEST=1, MIGRATE_DATABASE_URL and DATABASE_URL to run the change log checks",
)

LOG = "/v1/tenant/audit"
SECRET = "gateway-secret-value"


async def _log(client, **params):
    got = await client.get(LOG, params=params)
    assert got.status_code == 200, got.text
    return got.json()


def _value(entry, field):
    change = next(c for c in entry["changes"] if c["field"] == field)
    return change["old"], change["new"]


async def _name(db, staff_id):
    return await db.fetchval("SELECT full_name FROM tenant_data.staff WHERE id = $1::uuid", str(staff_id))


async def test_each_change_shows_who_and_old_and_new(shop):  # noqa: F811
    client, db, _tenant = shop
    boss = await client.get("/v1/tenant/auth/me")
    product = await _product(client, sku="PR-1")
    _, _, manager = await _staff(client, "manager")
    cashier_id, _, _cashier = await _staff(client, "cashier")

    priced = await client.patch(f"/v1/tenant/products/{product}", json={"sell_price": "95"}, headers=manager)
    assert priced.status_code == 200, priced.text
    lost = await client.post(
        "/v1/tenant/inventory/adjust", json={"sku": "PR-1", "qty": 2, "type": "damage"}, headers=manager
    )
    assert lost.status_code == 201, lost.text
    sale = await _sell(client, db, _order(product, paid="96.64"))
    draft = await client.post(
        "/v1/tenant/invoices",
        json={"lines": [{"product_id": product, "description": "A", "qty": 1, "unit_price": "95"}]},
        headers=manager,
    )
    assert draft.status_code == 201, draft.text
    assert (await client.post(f"/v1/tenant/invoices/{draft.json()['id']}/cancel")).status_code == 200
    promoted = await client.patch(f"/v1/tenant/staff/{cashier_id}", json={"role": "accountant"})
    assert promoted.status_code == 200, promoted.text
    back = await client.post(
        "/v1/tenant/invoices/returns",
        json={"invoice_id": str(sale["id"]), "reason": "x", "items": [{"product_id": product, "qty": 1}],
              "refund": {"payment_method": "cash", "request_id": str(uuid4())}},
    )
    assert back.status_code == 201, back.text

    manager_name = await _name(db, _uid(manager))
    boss_name = boss.json().get("full_name") if boss.status_code == 200 else None

    (price,) = (await _log(client, kind="price"))["items"]
    assert (price["actor_name"], price["subject"]) == (manager_name, "PR-1 · PR-1")
    assert [float(v) for v in _value(price, "sell_price")] == [89.9, 95.0]
    assert {c["field"] for c in price["changes"]} == {"sell_price"}

    stock = (await _log(client, kind="stock", q="pr-1"))["items"]
    damage = next(e for e in stock if _value(e, "transaction_type")[1] == "out")
    assert damage["actor_name"] == manager_name and float(_value(damage, "quantity")[1]) == 2
    assert not [e for e in stock if any(c["new"] == "sale" for c in e["changes"])]
    assert len((await _log(client, kind="stock", sales=True))["items"]) > len(stock)

    (cancelled,) = (await _log(client, kind="cancelled"))["items"]
    assert _value(cancelled, "status") == ("draft", "cancelled")
    assert cancelled["subject"].startswith(draft.json()["invoice_no"])

    role = next(e for e in (await _log(client, kind="staff"))["items"] if e["action"] == "UPDATE")
    assert _value(role, "role") == ("cashier", "accountant")
    assert role["actor_name"] != manager_name and role["actor_type"] == "staff"
    assert boss_name in (None, role["actor_name"])

    refund = next(e for e in (await _log(client, kind="payment"))["items"] if e["table"] == "invoice_refunds")
    assert refund["actor_name"] == role["actor_name"] and float(_value(refund, "amount")[1]) > 0

    mine = await _log(client, staff_id=_uid(manager))
    assert mine["items"] and {e["actor_name"] for e in mine["items"]} == {manager_name}
    assert (await _log(client, date_to="2000-01-01"))["total"] == 0
    assert not [e for e in (await _log(client, limit=100))["items"] if e["table"] == "ledger_entries"]


async def test_no_secret_is_stored_or_sent(shop):  # noqa: F811
    client, db, tenant = shop
    staff_id, _, _ = await _staff(client, "cashier")
    reset = await client.patch(f"/v1/tenant/staff/{staff_id}", json={"password": "password-second"})
    assert reset.status_code == 200, reset.text
    # No route sets a gateway secret: written straight, as whoever provisions the shop does.
    await db.execute(
        "UPDATE platform.tenant_settings SET sslcommerz_store_password = $2 WHERE tenant_id = $1", tenant, SECRET
    )

    rows = await db.fetch(
        "SELECT concat(old_values, new_values) AS body FROM tenant_data.audit_log WHERE tenant_id = $1", tenant
    )
    text = " ".join(r["body"] for r in rows) + (await client.get(LOG, params={"limit": 100})).text
    assert "password_hash" not in text and "$2b$" not in text
    assert "sslcommerz_store_password" not in text and SECRET not in text
    # That a secret changed is still on record.
    (settings,) = (await _log(client, kind="settings", q=""))["items"][:1]
    assert _value(settings, "secrets_changed")[1] == "true"
    password = next(e for e in (await _log(client, kind="staff"))["items"] if e["action"] == "UPDATE")
    assert [c["field"] for c in password["changes"]].count("secrets_changed") == 1


async def test_owner_only_and_own_shop_only(shop):  # noqa: F811
    client, _db, _tenant = shop
    await _product(client, sku="MINE-1")
    for role in ("manager", "accountant", "cashier"):
        _, _, headers = await _staff(client, role)
        assert (await client.get(LOG, headers=headers)).status_code == 403, role

    other = await seed_demo(_migrate_dsn())
    try:
        host = {"host": f"{other['subdomain']}.localhost"}
        login = await client.post(
            "/v1/tenant/auth/login",
            json={"username": other["username"], "password": other["password"]},
            headers={**host, "Authorization": ""},
        )
        assert login.status_code == 200, login.text
        theirs = await client.get(
            LOG, params={"limit": 100},
            headers={**host, "Authorization": f"Bearer {login.json()['access_token']}"},
        )
        assert theirs.status_code == 200 and "MINE-1" not in theirs.text
    finally:
        await drop_tenant(_migrate_dsn(), other["tenant_id"])


async def test_equal_times_page_without_repeat_or_gap(shop):  # noqa: F811
    client, db, tenant = shop
    await db.execute(
        """
        INSERT INTO tenant_data.audit_log (tenant_id, table_name, record_id, action, new_values, changed_by, changed_at)
        SELECT $1, 'tenant_data.customers', gen_random_uuid(), 'INSERT', '{"name_en": "Same"}', 'system', now()
        FROM generate_series(1, 60)
        """,
        tenant,
    )
    seen = []
    for offset in (0, 25, 50):
        page = await _log(client, q="same", offset=offset)
        assert page["total"] == 60
        seen += [e["id"] for e in page["items"]]
    assert len(seen) == len(set(seen)) == 60
