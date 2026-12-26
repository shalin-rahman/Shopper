"""Reports (VAT register, FIFO-cost analytics, stock valuation), platform admin and role checks on the scratch DB."""

from __future__ import annotations

import io
import os
from contextlib import asynccontextmanager
from datetime import timedelta
from decimal import Decimal
from uuid import uuid4

import asyncpg
import openpyxl
import pytest
from httpx import ASGITransport, AsyncClient

from core.clock import shop_now, shop_today
from core.config import clear_settings_cache
from tests.integration.seed import drop_tenant, seed_demo
from tests.integration.test_invoice_money import _customer, _pay
from tests.integration.test_sale_integrity import _order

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
        today = shop_today().isoformat()  # registers use Dhaka dates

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
                f"/v1/tenant/reports/summary?date_from={today}&date_to={today}",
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
            address = matched[0]["storefront_url"]
            assert f"//{shop['subdomain']}." in address

            suspended = await admin_client.patch(
                f"/v1/admin/tenants/{shop['tenant_id']}/status",
                json={"status": "suspended"},
                headers={"X-Shopper-Admin-Key": ADMIN_API_KEY},
            )
            assert suspended.status_code == 200, suspended.text
            assert suspended.json()["status"] == "suspended"
            assert suspended.json()["storefront_url"] == address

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
                # Nothing was bought from this supplier yet.
                "is_advance": True,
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


INVOICES = "/v1/tenant/invoices"


async def _sale(client, product_id, qty="1", discount="0", issue=True, **extra) -> dict:
    """An invoice at 100 a piece, without VAT."""
    made = await client.post(INVOICES, json={
        "invoice_no": f"S-{uuid4().hex[:8]}", "discount": discount,
        "lines": [{"product_id": product_id, "description": "A", "qty": qty, "unit_price": "100"}], **extra})
    assert made.status_code == 201, made.text
    if issue:
        issued = await client.post(f"{INVOICES}/{made.json()['id']}/issue")
        assert issued.status_code == 200, issued.text
    return made.json()


async def _give_back(client, invoice, product_id, refund=None):
    back = await client.post(f"{INVOICES}/returns", json={
        "invoice_id": invoice["id"], "reason": "x", "items": [{"product_id": product_id, "qty": "1"}],
        **({"refund": {"payment_method": refund, "request_id": str(uuid4())}} if refund else {})})
    assert back.status_code == 201, back.text


@pytest.mark.asyncio
async def test_summary_equals_a_hand_worked_example(live_settings):
    async with _seeded_app() as (app, shops, _dsn), _client(app, shops[0]["subdomain"]) as client:
        client.headers.update(await _login(client, shops[0]["username"], shops[0]["password"]))
        product = await _create_product(client, {}, stock=10)
        today, before = shop_today(), shop_today() - timedelta(days=2)

        # 4 x 100 less 40 = 360. Paid 200 in cash. One comes back at 90, so 70 is still due.
        first = await _sale(client, product, qty="4", discount="40")
        assert (await _pay(client, first["id"], "200")).status_code == 201
        await _give_back(client, first, product)
        # 100 paid by bKash, brought back, and the money returned by Nagad.
        second = await _sale(client, product)
        assert (await _pay(client, second["id"], "100", payment_method="bkash")).status_code == 201
        await _give_back(client, second, product, refund="nagad")
        # Neither of these is a sale.
        cancelled = await _sale(client, product)
        assert (await client.post(f"{INVOICES}/{cancelled['id']}/cancel")).status_code == 200
        await _sale(client, product, issue=False)
        # Sold and paid two days ago, but the phone sent it only now.
        late = {**_order(product, paid="96.64"), "createdAt": (shop_now() - timedelta(days=2)).isoformat()}
        punch = await client.post("/v1/tenant/pos/offline-punch", json=[late])
        assert punch.json()["rejected"] == [], punch.text

        async def summary(start, end):
            got = await client.get(
                "/v1/tenant/reports/summary", params={"date_from": str(start), "date_to": str(end)})
            assert got.status_code == 200, got.text
            body = got.json()
            money = {m["payment_method"]: (Decimal(m["received"]), Decimal(m["refunded"])) for m in body["collected"]}
            return body, money

        body, money = await summary(today, today)
        assert (body["sales_count"], Decimal(body["sales_total"])) == (2, 460)
        assert (body["returns_count"], Decimal(body["returns_total"])) == (2, 190)
        assert Decimal(body["due_created"]) == 70
        assert money == {"cash": (200, 0), "bkash": (100, 0), "nagad": (0, 100)}
        # 10 bought, 3 + 0 sold for good today and 1 on the till: 6 left at 60.
        assert Decimal(body["stock_value"]) == 360

        body, money = await summary(before, before)
        assert (body["sales_count"], Decimal(body["sales_total"])) == (1, Decimal("96.64"))
        assert money == {"cash": (Decimal("96.64"), 0)}

        body, money = await summary(before, today)
        assert Decimal(body["sales_total"]) == Decimal("556.64")
        assert money["cash"] == (Decimal("296.64"), 0)

        backwards = await client.get(
            "/v1/tenant/reports/summary", params={"date_from": str(today), "date_to": str(before)})
        assert backwards.status_code == 422


BY_DAY = "/v1/tenant/reports/sales-by-day"
EXPENSES = "/v1/tenant/expenses"


@pytest.mark.asyncio
async def test_sales_by_day_equals_a_hand_worked_example(live_settings):
    async with _seeded_app() as (app, shops, dsn), _client(app, shops[0]["subdomain"]) as client:
        client.headers.update(await _login(client, shops[0]["username"], shops[0]["password"]))
        product = await _create_product(client, {}, stock=10)
        today = shop_today()
        first_day, sold_day = today - timedelta(days=3), today - timedelta(days=2)

        # 2 x 100 with 15% VAT = 230, sold two days ago and paid today. One comes back today: 115, 15 of it VAT.
        invoice = await _create_and_issue_invoice(client, {}, product, qty=2)
        db = await asyncpg.connect(dsn)
        try:
            await db.execute(
                "UPDATE tenant_data.invoices SET created_at = created_at - interval '2 days' WHERE id = $1::uuid",
                invoice["id"])
        finally:
            await db.close()
        assert (await _pay(client, invoice["id"], "230")).status_code == 201
        await _give_back(client, invoice, product, refund="cash")
        # A till sale of the same day, sent only now: 89.90 and 6.74 VAT, 90 of it paid.
        late = {**_order(product, paid="90"), "createdAt": (shop_now() - timedelta(days=2)).isoformat()}
        assert (await client.post("/v1/tenant/pos/offline-punch", json=[late])).json()["rejected"] == []
        # Neither of these is a sale.
        cancelled = await _sale(client, product)
        assert (await client.post(f"{INVOICES}/{cancelled['id']}/cancel")).status_code == 200
        await _sale(client, product, issue=False)

        async def report(start, end):
            got = await client.get(BY_DAY, params={"date_from": str(start), "date_to": str(end)})
            assert got.status_code == 200, got.text
            return got.json()

        keys = ("sales_count", "sales_total", "returns_total", "net_total", "vat_total", "received", "refunded",
                "due_created")

        def values(row):
            return [Decimal(row[key]) for key in keys]

        body = await report(first_day, today)
        assert [row["day"] for row in body["days"]] == [
            f"{first_day + timedelta(days=n):%d-%m-%Y}" for n in range(4)]
        none = [Decimal(0)] * 8
        assert [values(row) for row in body["days"]] == [
            none,
            [Decimal(v) for v in ("2", "326.64", "0", "326.64", "36.74", "90", "0", "6.64")],
            none,
            [Decimal(v) for v in ("0", "0", "115", "-115", "-15", "230", "115", "0")],
        ]
        assert values(body["totals"]) == [
            Decimal(v) for v in ("2", "326.64", "115", "211.64", "21.74", "320", "115", "6.64")]

        for start, end in ((first_day, today), (sold_day, sold_day), (today, today)):
            totals = (await report(start, end))["totals"]
            summary = (await client.get(
                "/v1/tenant/reports/summary", params={"date_from": str(start), "date_to": str(end)})).json()
            for key in ("sales_count", "sales_total", "returns_total", "due_created"):
                assert Decimal(totals[key]) == Decimal(summary[key]), key
            for key in ("received", "refunded"):
                assert Decimal(totals[key]) == sum(Decimal(m[key]) for m in summary["collected"]), key

        got = await client.get(BY_DAY, params={
            "date_from": str(first_day), "date_to": str(today), "format": "xlsx"})
        assert got.status_code == 200 and f"sales_by_day_{first_day}_to_{today}.xlsx" in got.headers[
            "content-disposition"]
        sheet = list(openpyxl.load_workbook(io.BytesIO(got.content)).active.iter_rows(values_only=True))
        assert len(sheet) == 6 and sheet[1][0].date() == first_day
        assert sheet[-1][0] == "Total"
        assert [Decimal(str(v)) for v in sheet[-1][1:9]] == values(body["totals"])


@pytest.mark.asyncio
async def test_sales_by_day_takes_up_to_366_days(live_settings):
    async with _seeded_app() as (app, shops, _dsn), _client(app, shops[0]["subdomain"]) as client:
        client.headers.update(await _login(client, shops[0]["username"], shops[0]["password"]))
        today = shop_today()
        for days, status in ((0, 422), (1, 200), (366, 200), (367, 422)):
            got = await client.get(BY_DAY, params={
                "date_from": str(today - timedelta(days=days - 1)), "date_to": str(today)})
            assert got.status_code == status, got.text
            if status == 200:
                assert len(got.json()["days"]) == days
                assert set(map(Decimal, map(str, got.json()["totals"].values()))) == {0}


@pytest.mark.asyncio
async def test_summary_counts_an_old_collection_once_when_it_was_taken(live_settings):
    """An old collection has its own date. Tying it to an invoice later brings in no new money."""
    async with _seeded_app() as (app, shops, dsn), _client(app, shops[0]["subdomain"]) as client:
        client.headers.update(await _login(client, shops[0]["username"], shops[0]["password"]))
        invoice = await _sale(client, await _create_product(client, {}))
        customer = await _customer(client, "C1")
        today, before = shop_today(), shop_today() - timedelta(days=5)
        db = await asyncpg.connect(dsn)
        try:
            old = await db.fetchval(
                "INSERT INTO tenant_data.customer_collections"
                " (tenant_id, customer_id, amount, payment_method, collection_date)"
                " VALUES ($1, $2::uuid, 30, 'cash', $3) RETURNING id",
                shops[0]["tenant_id"], customer, before)
        finally:
            await db.close()
        tied = await client.post(f"/v1/tenant/customers/collections/{old}/apply", json={
            "invoice_id": invoice["id"], "amount": "30", "request_id": str(uuid4())})
        assert tied.status_code == 200, tied.text

        for day, received in ((before, ["30.0000"]), (today, [])):
            got = await client.get(
                "/v1/tenant/reports/summary", params={"date_from": str(day), "date_to": str(day)})
            assert [m["received"] for m in got.json()["collected"]] == received


@pytest.mark.asyncio
async def test_invoices_page_through_and_can_be_found(live_settings):
    async with _seeded_app() as (app, shops, dsn), _client(app, shops[0]["subdomain"]) as client:
        client.headers.update(await _login(client, shops[0]["username"], shops[0]["password"]))
        product = await _create_product(client, {}, stock=50)
        made = [await _sale(client, product, issue=False) for _ in range(30)]
        db = await asyncpg.connect(dsn)
        try:
            # The same moment for all: only the id decides the order.
            await db.execute(
                "UPDATE tenant_data.invoices SET created_at = '2026-10-05 20:30+00' WHERE tenant_id = $1",
                shops[0]["tenant_id"])
        finally:
            await db.close()

        async def find(**params):
            got = await client.get(INVOICES, params=params)
            assert got.status_code == 200, got.text
            return [row["id"] for row in got.json()]

        # As the page does it: ask for 26, show 25.
        first, second = await find(limit=26), await find(limit=26, offset=25)
        assert (len(first), len(second)) == (26, 5)
        assert sorted(first[:25] + second) == sorted(i["id"] for i in made)

        # 20:30 UTC on the 5th is the 6th in Bangladesh.
        assert len(await find(date_from="2026-10-06", date_to="2026-10-06", limit=100)) == 30
        assert await find(date_to="2026-10-05") == []

        customer = await client.post(
            "/v1/tenant/customers", json={"code": "C9", "name_en": "Karim Traders", "phone": "01899123456"})
        assert customer.status_code == 201, customer.text
        web = (await _sale(client, product, customer_id=customer.json()["id"]))["id"]
        order = {**_order(product), "customerName": "Rahim Uddin", "customerPhone": "01711000222"}
        punch = await client.post("/v1/tenant/pos/offline-punch", json=[order])
        assert punch.json()["rejected"] == [], punch.text
        (till,) = await find(q=order["orderNumber"])

        assert await find(q="01711000222") == await find(q="rahim") == [till]
        assert await find(q="1899123") == await find(q=" karim ") == [web]
        assert await find(q="%") == await find(q="_") == []
        assert sorted(await find(status="issued")) == sorted([web, till])
        assert await find(status="issued", q="karim", date_from=str(shop_today())) == [web]
        assert await find(status="cancelled") == []
        assert (await client.get(INVOICES, params={"status": "nonsense"})).status_code == 422


async def _category(dsn, tenant_id, name) -> str:
    db = await asyncpg.connect(dsn)
    try:
        return str(await db.fetchval(
            "INSERT INTO tenant_data.expense_categories (tenant_id, name_en, name_bn) VALUES ($1, $2, $3) RETURNING id",
            tenant_id, name, f"{name} bn"))
    finally:
        await db.close()


@pytest.mark.asyncio
async def test_expenses_of_a_range_are_added_up_beyond_the_page(live_settings):
    async with _seeded_app(count=2) as (app, shops, dsn), _client(app, shops[0]["subdomain"]) as client:
        client.headers.update(await _login(client, shops[0]["username"], shops[0]["password"]))
        rent, tea = [await _category(dsn, shops[0]["tenant_id"], name) for name in ("S14 rent", "S14 tea")]
        today = shop_today()
        month_start = today.replace(day=1)
        last_month = month_start - timedelta(days=1)

        async def spend(client, category, amount, day):
            made = await client.post(EXPENSES, json={
                "category_id": category, "amount": amount, "expense_date": str(day)})
            assert made.status_code == 201, made.text

        for category, amount, day in (
            (rent, "1000.50", month_start), (tea, "20.25", month_start), (tea, "30", today), (rent, "700", last_month),
        ):
            await spend(client, category, amount, day)
        # Another shop's money is never in the sums.
        async with _client(app, shops[1]["subdomain"]) as other:
            other.headers.update(await _login(other, shops[1]["username"], shops[1]["password"]))
            await spend(other, await _category(dsn, shops[1]["tenant_id"], "S14 rent"), "5000", today)

        async def listed(**params):
            got = await client.get(EXPENSES, params=params)
            assert got.status_code == 200, got.text
            body = got.json()
            return (len(body["items"]), Decimal(body["total"]),
                    [(c["category_id"], c["name_en"], c["name_bn"], Decimal(c["total"])) for c in body["by_category"]])

        month = {"date_from": str(month_start), "date_to": str(today)}
        by_category = [(rent, "S14 rent", "S14 rent bn", Decimal("1000.50")), (tea, "S14 tea", "S14 tea bn", Decimal("50.25"))]
        assert await listed(**month) == (3, Decimal("1050.75"), by_category)
        # The sums are of the whole range, whatever page is asked for.
        assert await listed(**month, limit=2) == (2, Decimal("1050.75"), by_category)
        assert await listed(**month, limit=2, offset=2) == (1, Decimal("1050.75"), by_category)
        assert await listed(date_to=str(last_month)) == (
            1, Decimal("700"), [(rent, "S14 rent", "S14 rent bn", Decimal("700"))])
        assert await listed(date_from=str(today + timedelta(days=1))) == (0, Decimal(0), [])

        # Without dates or a limit it is the whole list, as before.
        body = (await client.get(EXPENSES)).json()
        assert [e["amount"] for e in body["items"]][-1] == 700.0 and len(body["items"]) == 4
        assert Decimal(body["total"]) == Decimal("1750.75")

        wrong = await client.get(EXPENSES, params={"date_from": str(today), "date_to": str(last_month)})
        assert wrong.status_code == 422


@pytest.mark.asyncio
async def test_expiring_stock_is_counted_from_the_shops_day(live_settings, monkeypatch):
    async with _seeded_app() as (app, shops, _dsn), _client(app, shops[0]["subdomain"]) as client:
        client.headers.update(await _login(client, shops[0]["username"], shops[0]["password"]))
        product = await _create_product(client, {}, stock=0)
        sku = next(p["sku"] for p in (await client.get("/v1/tenant/products")).json() if p["id"] == product)
        # 01:00 in Bangladesh on a later day, when UTC is still on the day before.
        night = (shop_now() + timedelta(days=10)).replace(hour=1, minute=0)
        monkeypatch.setattr("core.clock.shop_now", lambda: night)
        for day in (night.date(), night.date() + timedelta(days=1)):
            got = await client.post("/v1/tenant/inventory/receive", json={
                "sku": sku, "qty": "1", "unit_cost": "5", "expiry_date": str(day)})
            assert got.status_code == 201, got.text

        async def expiring(days):
            rows = (await client.get("/v1/tenant/inventory/expiring", params={"days": days})).json()
            return [row["expiry_date"] for row in rows]

        assert await expiring(0) == [str(night.date())]
        assert await expiring(1) == [str(night.date()), str(night.date() + timedelta(days=1))]
