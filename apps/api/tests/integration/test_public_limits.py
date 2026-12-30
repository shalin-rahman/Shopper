"""Limits on the public pages (D35) on the scratch database."""

from __future__ import annotations

import asyncio
import os
from uuid import UUID, uuid4

import asyncpg
import pytest
from httpx import ASGITransport, AsyncClient

from core.config import clear_settings_cache
from tests.integration.seed import drop_tenant, seed_demo
from tests.integration.test_public_and_lifecycle import _login, _migrate_dsn

pytestmark = pytest.mark.skipif(
    not (
        os.getenv("INTEGRATION_TEST") == "1"
        and os.getenv("MIGRATE_DATABASE_URL")
        and os.getenv("DATABASE_URL")
    ),
    reason="Set INTEGRATION_TEST=1, MIGRATE_DATABASE_URL and DATABASE_URL to run the public limit tests",
)

ROOT = "shops.test"
ADMIN = {"X-Shopper-Admin-Key": "integration-admin-key-test-12345"}


@pytest.fixture
def live(monkeypatch):
    monkeypatch.setenv("TESTING", "0")
    monkeypatch.setenv("SHOPPER_ADMIN_API_KEY", ADMIN["X-Shopper-Admin-Key"])
    monkeypatch.setenv("ALLOW_TENANT_OVERRIDE", "false")
    monkeypatch.setenv("PLATFORM_ROOT_DOMAIN", ROOT)

    def set_env(**values):
        for key, value in values.items():
            monkeypatch.setenv(key, str(value))
        clear_settings_cache()

    clear_settings_cache()
    yield set_env
    clear_settings_cache()


def _client(app, subdomain: str | None) -> AsyncClient:
    # The shop comes from the Host, as on a real server.
    host = f"{subdomain}.{ROOT}" if subdomain else ROOT
    return AsyncClient(transport=ASGITransport(app=app), base_url=f"http://{host}")


def _body(subdomain: str) -> dict:
    return {
        "subdomain": subdomain,
        "company_name_en": "Limit shop",
        "company_name_bn": "দোকান",
        "admin_username": "owner",
        "admin_password": "nodi-pare-bari-9",
        "terms_version": "2026-12-01",
    }


async def _register(app, subdomain: str, address: str):
    async with _client(app, None) as client:
        return await client.post("/v1/register", json=_body(subdomain), headers={"X-Real-IP": address})


def _address() -> str:
    return f"10.{uuid4().int % 250}.{uuid4().int % 250}.{uuid4().int % 250}"


async def _drop(*subdomains: str) -> None:
    conn = await asyncpg.connect(_migrate_dsn())
    try:
        ids = [
            r["id"]
            for r in await conn.fetch(
                "SELECT id FROM platform.tenants WHERE subdomain = ANY($1::text[])", list(subdomains)
            )
        ]
    finally:
        await conn.close()
    for tenant_id in ids:
        await drop_tenant(_migrate_dsn(), tenant_id)


async def _allowed(app, domain: str) -> bool:
    async with _client(app, None) as client:
        resp = await client.get("/v1/register/certificate-allowed", params={"domain": domain})
    assert resp.status_code == 200, resp.text
    return resp.json()["allowed"]


@pytest.mark.asyncio
async def test_the_fourth_shop_of_a_day_is_refused(live):
    from main import app

    live(REGISTRATION_DAILY_LIMIT=3, REGISTRATION_MIN_SECONDS=0)
    address = _address()
    names = [f"lim{uuid4().hex[:10]}" for _ in range(4)]
    try:
        async with app.router.lifespan_context(app):
            for name in names[:3]:
                assert (await _register(app, name, address)).status_code == 201
            # A name already taken makes no shop, but the day is used up all the same.
            last = await _register(app, names[3], address)
            assert last.status_code == 429, last.text
            assert 0 < int(last.headers["Retry-After"]) <= 86_400
            other = await _register(app, names[3], _address())
            assert other.status_code == 201, other.text
    finally:
        await _drop(*names)


@pytest.mark.asyncio
async def test_two_tries_must_be_some_time_apart(live):
    from main import app

    live(REGISTRATION_DAILY_LIMIT=3, REGISTRATION_MIN_SECONDS=30)
    address = _address()
    names = [f"gap{uuid4().hex[:10]}" for _ in range(2)]
    try:
        async with app.router.lifespan_context(app):
            assert (await _register(app, names[0], address)).status_code == 201
            second = await _register(app, names[1], address)
            assert second.status_code == 429
            assert 0 < int(second.headers["Retry-After"]) <= 30
    finally:
        await _drop(*names)


@pytest.mark.asyncio
async def test_a_pending_shop_is_approved_or_refused(live):
    from main import app

    live(REGISTRATION_APPROVAL="true", TRIAL_DAYS=10)
    names = [f"pen{uuid4().hex[:10]}" for _ in range(2)]
    login = {"username": "owner", "password": "nodi-pare-bari-9"}
    try:
        async with app.router.lifespan_context(app):
            ids = []
            for name in names:
                made = await _register(app, name, _address())
                assert made.status_code == 201, made.text
                assert made.json()["status"] == "pending"
                ids.append(made.json()["tenant_id"])
                async with _client(app, name) as client:
                    signin = await client.post("/v1/tenant/auth/login", json=login)
                assert signin.status_code == 403
                assert signin.json()["detail"] == "This shop is waiting for approval"
                assert await _allowed(app, f"{name}.{ROOT}")

            async with _client(app, None) as client:
                for tenant_id, status in zip(ids, ("trialing", "refused"), strict=True):
                    resp = await client.patch(
                        f"/v1/admin/tenants/{tenant_id}/status",
                        json={"status": status},
                        headers=ADMIN,
                    )
                    assert resp.status_code == 200, resp.text

            async with _client(app, names[0]) as client:
                await _login(client, **login)
            async with _client(app, names[1]) as client:
                assert (await client.post("/v1/tenant/auth/login", json=login)).status_code == 404
            assert await _allowed(app, f"{names[0]}.{ROOT}")
            assert not await _allowed(app, f"{names[1]}.{ROOT}")

        conn = await asyncpg.connect(_migrate_dsn())
        try:
            # The trial starts at approval.
            days = await conn.fetchval(
                "SELECT round(extract(epoch FROM trial_ends_at - now()) / 86400) "
                "FROM platform.tenants WHERE id = $1",
                UUID(ids[0]),
            )
        finally:
            await conn.close()
        assert days == 10
    finally:
        await _drop(*names)


@pytest.mark.asyncio
async def test_no_certificate_for_an_unknown_name(live):
    from main import app

    shop = await seed_demo(_migrate_dsn())
    try:
        async with app.router.lifespan_context(app):
            assert await _allowed(app, f"{shop['subdomain']}.{ROOT}")
            for domain in (f"nobody{uuid4().hex[:8]}.{ROOT}", f"a.{shop['subdomain']}.{ROOT}", "other.example"):
                assert not await _allowed(app, domain)
    finally:
        await drop_tenant(_migrate_dsn(), shop["tenant_id"])


@pytest.mark.asyncio
async def test_a_slow_gateway_holds_nothing_and_two_clicks_make_one_payment(live, monkeypatch):
    import routers.storefront as storefront
    from main import app

    release = asyncio.Event()
    calls = []

    class SlowGateway:
        async def initiate_payment(self, body, *args):
            calls.append(body.order_id)
            await release.wait()
            return {"gateway_transaction_id": f"TX-{body.order_id}", "gateway_url": "https://pay.example/x"}

    monkeypatch.setattr(storefront, "get_gateway", lambda gateway, settings: SlowGateway())
    shop = await seed_demo(_migrate_dsn())
    try:
        async with app.router.lifespan_context(app):
            async with _client(app, shop["subdomain"]) as client:
                auth = await _login(client, shop["username"], shop["password"])
                invoice = await client.post(
                    "/v1/tenant/invoices",
                    json={"lines": [{"description": "Rice", "qty": "1", "unit_price": "100"}]},
                    headers=auth,
                )
                assert invoice.status_code == 201, invoice.text
                invoice_id = invoice.json()["id"]
                issued = await client.post(f"/v1/tenant/invoices/{invoice_id}/issue", headers=auth)
                assert issued.status_code == 200, issued.text
                signed = await client.post(f"/v1/tenant/invoices/{invoice_id}/checkout-link", headers=auth)
                assert signed.status_code == 200, signed.text
                link = signed.json()
                url = f"/v1/storefront/checkout/{invoice_id}"
                params = {"t": link["token"], "e": link["expires"]}
                pay = {"gateway": "sslcommerz", "amount": "100", "invoice_id": invoice_id}

                clicks = [asyncio.create_task(client.post(f"{url}/pay", params=params, json=pay)) for _ in range(2)]
                async with asyncio.timeout(20):
                    while len(calls) < 2:
                        await asyncio.sleep(0.05)
                    # The invoice row is free while the gateway is slow.
                    conn = await asyncpg.connect(_migrate_dsn())
                    try:
                        async with conn.transaction():
                            await conn.execute(
                                "SELECT 1 FROM tenant_data.invoices WHERE id = $1 FOR UPDATE NOWAIT", UUID(invoice_id)
                            )
                    finally:
                        await conn.close()
                    view = await client.get(url, params=params)
                release.set()
                results = await asyncio.gather(*clicks)
                assert sorted(r.status_code for r in results) == [201, 409], [r.text for r in results]

                assert view.status_code == 200, view.text
                assert set(view.json()) == {
                    "id", "invoice_no", "subtotal", "discount", "total_vat", "rounding",
                    "total_amount", "amount_paid", "balance_due", "status", "lines",
                }
                assert set(view.json()["lines"][0]) == {
                    "id", "description", "qty", "unit_price", "vat_rate_pct", "vat_amount",
                    "line_total", "pack_qty", "pack_factor",
                }

        conn = await asyncpg.connect(_migrate_dsn())
        try:
            made = await conn.fetchval(
                "SELECT count(*) FROM tenant_data.payments WHERE invoice_id = $1", UUID(invoice_id)
            )
        finally:
            await conn.close()
        assert made == 1
    finally:
        await drop_tenant(_migrate_dsn(), shop["tenant_id"])
