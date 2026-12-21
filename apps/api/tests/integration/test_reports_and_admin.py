"""Reports (VAT register, FIFO-cost analytics, stock valuation), platform admin and role checks on the scratch DB."""

from __future__ import annotations

import os
from contextlib import asynccontextmanager
from datetime import date
from decimal import Decimal
from uuid import uuid4

import asyncpg
import pytest
from httpx import ASGITransport, AsyncClient

from core.config import clear_settings_cache
from tests.integration.seed import drop_tenant, seed_demo

pytestmark = pytest.mark.skipif(
    not (
        os.getenv("INTEGRATION_TEST") == "1"
        and os.getenv("MIGRATE_DATABASE_URL")
        and os.getenv("DATABASE_URL")
    ),
    reason="Set INTEGRATION_TEST=1, MIGRATE_DATABASE_URL and DATABASE_URL to run report and admin integration tests",
)

ADMIN_API_KEY = "integration-admin-key-test-12345"


def _migrate_dsn() -> str:
    from core.config import get_settings

    settings = get_settings()
    return settings.normalize_dsn(settings.migrate_database_url)


@pytest.fixture
def live_settings(monkeypatch):
    # conftest sets TESTING=1, which makes the app skip the database.
    monkeypatch.setenv("TESTING", "0")
    monkeypatch.setenv("ALLOW_TENANT_OVERRIDE", "true")
    monkeypatch.setenv("SHOPPER_ADMIN_API_KEY", ADMIN_API_KEY)
    clear_settings_cache()
    yield
    clear_settings_cache()


def _client(app, subdomain: str | None) -> AsyncClient:
    base = f"http://{subdomain}.localhost" if subdomain else "http://localhost"
    return AsyncClient(transport=ASGITransport(app=app), base_url=base)


async def _login(client: AsyncClient, username: str, password: str) -> dict:
    resp = await client.post("/v1/tenant/auth/login", json={"username": username, "password": password})
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


@asynccontextmanager
async def _seeded_app(count: int = 1):
    from main import app

    dsn = _migrate_dsn()
    shops: list[dict] = []
    try:
        for _ in range(count):
            shops.append(await seed_demo(dsn))
        async with app.router.lifespan_context(app):
            yield app, shops, dsn
    finally:
        for shop in shops:
            await drop_tenant(dsn, shop["tenant_id"])


async def _create_product(client: AsyncClient, auth: dict, stock: int = 10) -> str:
    resp = await client.post(
        "/v1/tenant/products",
        json={
            "sku": f"RP-{uuid4().hex[:6]}",
            "name_en": "Report Item",
            "name_bn": "রিপোর্ট পণ্য",
            "buy_price": "60.00",
            "sell_price": "100.00",
            "vat_rate_pct": "15.0",
            "stock_quantity": stock,
        },
        headers=auth,
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


async def _create_and_issue_invoice(client: AsyncClient, auth: dict, product_id: str, qty: int) -> dict:
    create_resp = await client.post(
        "/v1/tenant/invoices",
        json={
            "invoice_no": f"INV-RP-{uuid4().hex[:8]}",
            "lines": [
                {
                    "product_id": product_id,
                    "description": "Report Item",
                    "qty": str(qty),
                    "unit_price": "100.00",
                    "vat_rate_pct": "15.0",
                }
            ],
        },
        headers=auth,
    )
    assert create_resp.status_code == 201, create_resp.text
    invoice = create_resp.json()

    issue_resp = await client.post(f"/v1/tenant/invoices/{invoice['id']}/issue", headers=auth)
    assert issue_resp.status_code == 200, issue_resp.text
    return issue_resp.json()


@pytest.mark.asyncio
async def test_reports_vat_register_and_business_analytics_use_fifo_cogs_and_isolate_tenants(live_settings):
    async with _seeded_app(count=2) as (app, shops, _dsn):
        shop_a, shop_b = shops
        today = date.today().isoformat()

        async with _client(app, shop_a["subdomain"]) as client_a:
            auth_a = await _login(client_a, shop_a["username"], shop_a["password"])
            product_id = await _create_product(client_a, auth_a, stock=10)
            invoice = await _create_and_issue_invoice(client_a, auth_a, product_id, qty=4)

            ret = await client_a.post(
                "/v1/tenant/invoices/returns",
                json={
                    "invoice_id": invoice["id"],
                    "reason": "Damaged unit",
                    "items": [{"product_id": product_id, "qty": "1"}],
                },
                headers=auth_a,
            )
            assert ret.status_code == 201, ret.text
            note = ret.json()

            # Mushak 6.3 + 6.7 register totals net 4 sold - 1 returned = 3 units @ 100 + 15% VAT = 45.
            vat_resp = await client_a.get(
                "/v1/tenant/reports/vat-register",
                params={"start_date": today, "end_date": today},
                headers=auth_a,
            )
            assert vat_resp.status_code == 200, vat_resp.text
            vat = vat_resp.json()
            assert {line["invoice_no"] for line in vat["lines"]} == {invoice["invoice_no"], note["note_no"]}
            assert Decimal(str(vat["total_taxable_value"])) == Decimal("300")
            assert Decimal(str(vat["total_vat_amount"])) == Decimal("45")

            # Remaining stock is 7 units @ WAC 60 = 420.
            val_resp = await client_a.get("/v1/tenant/reports/stock-valuation", headers=auth_a)
            assert val_resp.status_code == 200, val_resp.text
            val = val_resp.json()
            assert Decimal(str(val["total_inventory_value"])) == Decimal("420")

            # Net 3 sold units @ FIFO cost 60 * 12 months = 2160 (must NOT equal sell price 300 * 12 = 3600).
            analytics_resp = await client_a.get("/v1/tenant/reports/business-analytics", headers=auth_a)
            assert analytics_resp.status_code == 200, analytics_resp.text
            analytics = analytics_resp.json()
            assert Decimal(str(analytics["cogs_annualized"])) == Decimal("2160")
            assert Decimal(str(analytics["average_inventory_value"])) == Decimal("420")
            assert Decimal(str(analytics["inventory_turnover_ratio"])) > Decimal("5")

            # Cashiers cannot read accounting/compliance reports.
            cashier_create = await client_a.post(
                "/v1/tenant/staff",
                json={
                    "username": "cashier_rpt",
                    "password": "password-cashier",
                    "full_name": "Cashier Report Test",
                    "role": "cashier",
                },
                headers=auth_a,
            )
            assert cashier_create.status_code == 201, cashier_create.text
            cashier_auth = await _login(client_a, "cashier_rpt", "password-cashier")
            for path in (
                f"/v1/tenant/reports/vat-register?start_date={today}&end_date={today}",
                "/v1/tenant/reports/stock-valuation",
                "/v1/tenant/reports/business-analytics",
            ):
                forbidden = await client_a.get(path, headers=cashier_auth)
                assert forbidden.status_code == 403, (path, forbidden.text)

        # Shop B sees empty reports with zero leakage from Shop A.
        async with _client(app, shop_b["subdomain"]) as client_b:
            auth_b = await _login(client_b, shop_b["username"], shop_b["password"])
            vat_b = await client_b.get(
                "/v1/tenant/reports/vat-register",
                params={"start_date": today, "end_date": today},
                headers=auth_b,
            )
            assert vat_b.status_code == 200, vat_b.text
            assert vat_b.json()["lines"] == []
            assert Decimal(str(vat_b.json()["total_vat_amount"])) == Decimal("0")

            analytics_b = await client_b.get("/v1/tenant/reports/business-analytics", headers=auth_b)
            assert analytics_b.status_code == 200, analytics_b.text
            assert Decimal(str(analytics_b.json()["cogs_annualized"])) == Decimal("0")
            assert Decimal(str(analytics_b.json()["average_inventory_value"])) == Decimal("0")


@pytest.mark.asyncio
async def test_admin_endpoints_auth_status_transition_and_audit_log(live_settings):
    async with _seeded_app(count=1) as (app, shops, dsn):
        shop = shops[0]

        async with _client(app, shop["subdomain"]) as tenant_client:
            staff_auth = await _login(tenant_client, shop["username"], shop["password"])

        async with _client(app, None) as admin_client:
            # Missing, wrong, and tenant-staff JWT headers must all be rejected.
            assert (await admin_client.get("/v1/admin/tenants")).status_code == 401
            assert (
                await admin_client.get("/v1/admin/tenants", headers={"X-Shopper-Admin-Key": "wrong-key"})
            ).status_code == 401
            assert (await admin_client.get("/v1/admin/tenants", headers=staff_auth)).status_code == 401

            listed = await admin_client.get("/v1/admin/tenants", headers={"X-Shopper-Admin-Key": ADMIN_API_KEY})
            assert listed.status_code == 200, listed.text
            matched = [t for t in listed.json()["items"] if t["subdomain"] == shop["subdomain"]]
            assert len(matched) == 1
            assert matched[0]["status"] == "active"

            suspended = await admin_client.patch(
                f"/v1/admin/tenants/{shop['tenant_id']}/status",
                json={"status": "suspended"},
                headers={"X-Shopper-Admin-Key": ADMIN_API_KEY},
            )
            assert suspended.status_code == 200, suspended.text
            assert suspended.json()["status"] == "suspended"

        # Verify platform admin status change wrote to audit_log inside tenant_data.
        conn = await asyncpg.connect(dsn)
        try:
            audit_rows = await conn.fetch(
                """
                SELECT table_name, action, old_values->>'status' AS old_status,
                       new_values->>'status' AS new_status, changed_by
                  FROM tenant_data.audit_log
                 WHERE tenant_id = $1 AND table_name = 'platform.tenants'
                """,
                shop["tenant_id"],
            )
        finally:
            await conn.close()
        assert len(audit_rows) == 1
        assert audit_rows[0]["action"] == "UPDATE"
        assert audit_rows[0]["old_status"] == "active"
        assert audit_rows[0]["new_status"] == "suspended"
        assert audit_rows[0]["changed_by"] == "platform-admin"

        # Suspended tenant loses login access immediately; reactivation restores it.
        async with _client(app, shop["subdomain"]) as tenant_client:
            blocked_login = await tenant_client.post(
                "/v1/tenant/auth/login",
                json={"username": shop["username"], "password": shop["password"]},
            )
            assert blocked_login.status_code == 404, blocked_login.text

        async with _client(app, None) as admin_client:
            reactivated = await admin_client.patch(
                f"/v1/admin/tenants/{shop['tenant_id']}/status",
                json={"status": "active"},
                headers={"X-Shopper-Admin-Key": ADMIN_API_KEY},
            )
            assert reactivated.status_code == 200, reactivated.text
            assert reactivated.json()["status"] == "active"

        async with _client(app, shop["subdomain"]) as tenant_client:
            await _login(tenant_client, shop["username"], shop["password"])


@pytest.mark.asyncio
async def test_role_enforcement_on_accounts_procurement_and_staff_with_real_db(live_settings):
    async with _seeded_app(count=1) as (app, shops, dsn):
        shop = shops[0]

        conn = await asyncpg.connect(dsn)
        try:
            await conn.execute("SELECT tenant_data.provision_system_accounts($1)", shop["tenant_id"])
            supplier_id = await conn.fetchval(
                """
                INSERT INTO tenant_data.suppliers (tenant_id, code, name_en, name_bn)
                VALUES ($1, 'SUP-INT', 'Integration Supplier', 'সাপ্লায়ার')
                RETURNING id
                """,
                shop["tenant_id"],
            )
        finally:
            await conn.close()

        async with _client(app, shop["subdomain"]) as client:
            admin_auth = await _login(client, shop["username"], shop["password"])

            for username, role in (("cashier_acl", "cashier"), ("accountant_acl", "accountant")):
                created = await client.post(
                    "/v1/tenant/staff",
                    json={
                        "username": username,
                        "password": "password-role-test",
                        "full_name": f"Test {role}",
                        "role": role,
                    },
                    headers=admin_auth,
                )
                assert created.status_code == 201, created.text

            cashier_auth = await _login(client, "cashier_acl", "password-role-test")
            accountant_auth = await _login(client, "accountant_acl", "password-role-test")

            transfer_body = {
                "from_account_code": "1000",
                "to_account_code": "1001",
                "amount": "250.00",
                "description": "Deposit to bank",
            }
            supplier_payment_body = {
                "supplier_id": str(supplier_id),
                "payment_no": f"SP-{uuid4().hex[:6]}",
                "amount": "150.00",
                "payment_method": "bank",
            }
            staff_body = {
                "username": "blocked_user",
                "password": "password-role-test",
                "full_name": "Should Not Be Created",
                "role": "cashier",
            }

            # Cashier is rejected across all three protected operations.
            assert (await client.post("/v1/tenant/accounts/transfer", json=transfer_body, headers=cashier_auth)).status_code == 403
            assert (await client.post("/v1/tenant/procurement/payments", json=supplier_payment_body, headers=cashier_auth)).status_code == 403
            assert (await client.post("/v1/tenant/staff", json=staff_body, headers=cashier_auth)).status_code == 403

            # Accountant passes accountant-gated endpoints, but is still blocked from creating staff.
            transfer_ok = await client.post("/v1/tenant/accounts/transfer", json=transfer_body, headers=accountant_auth)
            assert transfer_ok.status_code == 201, transfer_ok.text

            payment_ok = await client.post("/v1/tenant/procurement/payments", json=supplier_payment_body, headers=accountant_auth)
            assert payment_ok.status_code == 201, payment_ok.text

            assert (await client.post("/v1/tenant/staff", json=staff_body, headers=accountant_auth)).status_code == 403
