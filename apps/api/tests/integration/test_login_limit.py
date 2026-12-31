"""V9: a password can be tried only a few times."""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import asyncpg
import pytest

from conftest import SUPERUSER_NAME, SUPERUSER_PASSWORD
from core.config import clear_settings_cache
from services import login_limit
from tests.integration.test_reports_and_admin import (  # noqa: F401
    _client,
    _login,
    _seeded_app,
    live_settings,
    pytestmark as _integration,
)

pytestmark = [_integration, pytest.mark.usefixtures("live_settings")]

LOGIN = "/v1/tenant/auth/login"
HOME = "203.0.113.7"


async def _try(client, username: str, password: str = "wrong-password", address: str = HOME, url: str = LOGIN):
    return await client.post(
        url, json={"username": username, "password": password}, headers={"X-Real-IP": address}
    )


async def _wrong(client, username: str, times: int, **kw) -> None:
    for _ in range(times):
        assert (await _try(client, username, **kw)).status_code == 401


@pytest.fixture
def clock(monkeypatch):
    """Moves the limit's time forward."""
    ahead = [timedelta(0)]
    monkeypatch.setattr(login_limit, "_now", lambda: datetime.now(timezone.utc) + ahead[0])

    def forward(**kw):
        ahead[0] += timedelta(**kw)

    return forward


@pytest.fixture
async def _clean_platform_account():
    """The platform admin's tries are not tied to a shop, so no dropped shop takes them along."""
    yield
    from tests.integration.test_reports_and_admin import _migrate_dsn

    conn = await asyncpg.connect(_migrate_dsn())
    try:
        await conn.execute("DELETE FROM platform.login_attempts WHERE tenant_id IS NULL")
    finally:
        await conn.close()


async def test_sixth_try_waits_even_with_the_right_password_and_only_there(clock):
    async with _seeded_app(2) as (app, (shop, other), _):
        async with _client(app, shop["subdomain"]) as client, _client(app, other["subdomain"]) as next_door:
            name, right = shop["username"], shop["password"]
            await _wrong(client, name, 5)
            refused = await _try(client, f" {name.upper()} ", right)
            assert refused.status_code == 429
            assert 0 < int(refused.headers["Retry-After"]) <= 900
            assert (await _try(client, name, right)).status_code == 429
            # Another address, and the same name in another shop, are not touched.
            assert (await _try(client, name, right, "203.0.113.8")).status_code == 200
            assert (await _try(next_door, other["username"], other["password"])).status_code == 200
            # Tries during the wait do not make it longer.
            clock(minutes=15, seconds=1)
            assert (await _try(client, name, right)).status_code == 200


async def test_after_the_wait_there_are_five_new_tries(clock):
    async with _seeded_app() as (app, (shop,), _):
        async with _client(app, shop["subdomain"]) as client:
            await _wrong(client, shop["username"], 5)
            clock(minutes=15, seconds=1)
            await _wrong(client, shop["username"], 5)
            assert (await _try(client, shop["username"])).status_code == 429


async def test_unknown_name_gets_the_same_answers(clock):
    async with _seeded_app() as (app, (shop,), _):
        async with _client(app, shop["subdomain"]) as client:
            answers = []
            for name in (shop["username"], f"nobody-{uuid4().hex[:6]}"):
                tries = [await _try(client, name) for _ in range(6)]
                answers.append([(r.status_code, r.json()["detail"], "retry-after" in r.headers) for r in tries])
            assert answers[0] == answers[1]
            assert [a[0] for a in answers[0]] == [401] * 5 + [429]


async def test_right_password_clears_the_count_of_its_address():
    async with _seeded_app() as (app, (shop,), dsn):
        async with _client(app, shop["subdomain"]) as client:
            await _wrong(client, shop["username"], 4)
            await _wrong(client, shop["username"], 1, address="203.0.113.8")
            assert (await _try(client, shop["username"], shop["password"])).status_code == 200
            conn = await asyncpg.connect(dsn)
            try:
                left = await conn.fetch(
                    "SELECT address FROM platform.login_attempts WHERE tenant_id = $1", shop["tenant_id"]
                )
            finally:
                await conn.close()
            assert [r["address"] for r in left] == ["203.0.113.8"]
            await _wrong(client, shop["username"], 5)


async def test_fifty_wrong_from_many_addresses_stop_the_account_everywhere(clock):
    async with _seeded_app() as (app, (shop,), _):
        async with _client(app, shop["subdomain"]) as client:
            name, right = shop["username"], shop["password"]
            for n in range(50):
                assert (await _try(client, name, address=f"198.51.100.{n + 1}")).status_code == 401
            assert (await _try(client, name, right, "192.0.2.1")).status_code == 429
            clock(minutes=15, seconds=1)
            assert (await _try(client, name, right, "192.0.2.1")).status_code == 200


async def test_tries_at_the_same_moment_all_count():
    async with _seeded_app() as (app, (shop,), _):
        async with _client(app, shop["subdomain"]) as client:
            await _wrong(client, shop["username"], 3)
            codes = [r.status_code for r in await asyncio.gather(*(_try(client, shop["username"]) for _ in range(4)))]
            assert sorted(codes) == [401, 401, 429, 429]


async def test_a_new_password_from_the_admin_ends_the_wait():
    async with _seeded_app() as (app, (shop,), _):
        async with _client(app, shop["subdomain"]) as client:
            admin = await _login(client, shop["username"], shop["password"])
            made = await client.post("/v1/tenant/staff", headers=admin, json={
                "username": "till-one", "password": "first-password", "full_name": "Till", "role": "cashier"})
            assert made.status_code == 201, made.text
            await _wrong(client, "till-one", 5)
            url = f"/v1/tenant/staff/{made.json()['id']}"
            assert (await client.patch(url, headers=admin, json={"full_name": "Till 1"})).status_code == 200
            assert (await _try(client, "till-one", "first-password")).status_code == 429
            changed = await client.patch(url, headers=admin, json={"password": "second-password"})
            assert changed.status_code == 200, changed.text
            assert (await _try(client, "till-one", "second-password")).status_code == 200


async def test_the_platform_account_is_one_account_in_every_shop(clock, _clean_platform_account):
    admin_login = "/v1/admin/login"
    async with _seeded_app() as (app, (shop,), _):
        async with _client(app, None) as platform, _client(app, shop["subdomain"]) as client:
            await _wrong(platform, SUPERUSER_NAME, 3, url=admin_login)
            await _wrong(client, SUPERUSER_NAME, 2)
            refused = await _try(platform, SUPERUSER_NAME, SUPERUSER_PASSWORD, url=admin_login)
            assert refused.status_code == 429 and refused.headers["Retry-After"]
            assert (await _try(client, SUPERUSER_NAME, SUPERUSER_PASSWORD)).status_code == 429
            clock(minutes=15, seconds=1)
            assert (await _try(platform, SUPERUSER_NAME, SUPERUSER_PASSWORD, url=admin_login)).status_code == 200


async def test_old_tries_are_removed_and_no_name_is_kept(clock):
    async with _seeded_app() as (app, (shop,), dsn):
        async with _client(app, shop["subdomain"]) as client:
            await _wrong(client, "01712345678", 2)
            clock(hours=3)
            await _wrong(client, "01712345678", 1)
            conn = await asyncpg.connect(dsn)
            try:
                rows = await conn.fetch(
                    "SELECT * FROM platform.login_attempts WHERE tenant_id = $1", shop["tenant_id"]
                )
            finally:
                await conn.close()
            assert len(rows) == 1 and "01712345678" not in str(dict(rows[0]))


async def test_wrong_admin_keys_are_limited_per_address(clock, _clean_platform_account, monkeypatch):
    monkeypatch.setenv("SHOPPER_ADMIN_API_KEY", "k" * 32)
    clear_settings_cache()

    async def open_with(client, key: str, address: str = HOME):
        return await client.get(
            "/v1/admin/tenants", headers={"X-Shopper-Admin-Key": key, "X-Real-IP": address})

    async with _seeded_app() as (app, (shop,), _):
        async with _client(app, shop["subdomain"]) as client:
            # The right key is not counted, however often it is used.
            for _ in range(8):
                assert (await open_with(client, "k" * 32)).status_code == 200
            for _ in range(5):
                assert (await open_with(client, "wrong-key")).status_code == 401
            refused = await open_with(client, "wrong-key")
            assert refused.status_code == 429
            assert 0 < int(refused.headers["Retry-After"]) <= 900
            assert (await open_with(client, "k" * 32)).status_code == 429
            assert (await open_with(client, "k" * 32, "203.0.113.8")).status_code == 200
            clock(minutes=15, seconds=1)
            assert (await open_with(client, "k" * 32)).status_code == 200


async def test_changing_a_password_has_the_same_limit(clock):
    async with _seeded_app() as (app, (shop,), _):
        async with _client(app, shop["subdomain"]) as client:
            signed_in = await _try(client, shop["username"], shop["password"])
            auth = {"Authorization": f"Bearer {signed_in.json()['access_token']}", "X-Real-IP": HOME}

            async def change(current):
                return await client.post(
                    "/v1/tenant/auth/password",
                    json={"current_password": current, "new_password": "another-secret-9"},
                    headers=auth,
                )

            for _ in range(5):
                assert (await change("nope-nope-1")).status_code == 403
            refused = await change(shop["password"])
            assert refused.status_code == 429, refused.text
            assert int(refused.headers["Retry-After"]) > 0
            clock(minutes=15, seconds=1)
            assert (await change(shop["password"])).status_code in (200, 204)


async def test_the_server_set_password_is_refused_without_counting_tries(clock):
    async with _seeded_app() as (app, (shop,), _):
        async with _client(app, shop["subdomain"]) as client:
            signed_in = await _try(client, SUPERUSER_NAME, SUPERUSER_PASSWORD)
            auth = {"Authorization": f"Bearer {signed_in.json()['access_token']}", "X-Real-IP": HOME}
            body = {"current_password": "nope-nope-1", "new_password": "another-secret-9"}
            for _ in range(7):
                refused = await client.post("/v1/tenant/auth/password", json=body, headers=auth)
                assert refused.status_code == 409, refused.text
