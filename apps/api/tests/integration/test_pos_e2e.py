"""POS flow end to end through the API on the scratch database, with a seeded tenant."""

from __future__ import annotations

import os
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import asyncpg
import pytest
from httpx import ASGITransport, AsyncClient

from core.clock import SHOP_TZ, shop_today
from core.config import clear_settings_cache
from tests.integration.seed import drop_tenant, seed_demo

pytestmark = pytest.mark.skipif(
    not (
        os.getenv("INTEGRATION_TEST") == "1"
        and os.getenv("MIGRATE_DATABASE_URL")
        and os.getenv("DATABASE_URL")
    ),
    reason="Set INTEGRATION_TEST=1, MIGRATE_DATABASE_URL and DATABASE_URL to run the POS flow",
)


def _migrate_dsn() -> str:
    from core.config import get_settings

    settings = get_settings()
    return settings.normalize_dsn(settings.migrate_database_url)


@pytest.fixture
def live_settings(monkeypatch):
    # conftest sets TESTING=1, which makes the app skip the database.
    monkeypatch.setenv("TESTING", "0")
    monkeypatch.setenv("ALLOW_TENANT_OVERRIDE", "true")
    clear_settings_cache()
    yield
    clear_settings_cache()


async def test_pos_e2e_flow(live_settings):
    from main import app

    dsn = _migrate_dsn()
    seeded = await seed_demo(dsn)
    try:
        async with app.router.lifespan_context(app):
            transport = ASGITransport(app=app)
            async with AsyncClient(
                transport=transport, base_url=f"http://{seeded['subdomain']}.localhost"
            ) as client:
                login = await client.post(
                    "/v1/tenant/auth/login",
                    json={"username": seeded["username"], "password": seeded["password"]},
                )
                assert login.status_code == 200, login.text
                auth = {"Authorization": f"Bearer {login.json()['access_token']}"}

                product = await client.post(
                    "/v1/tenant/products",
                    json={
                        "sku": f"E2E-{uuid4().hex[:6]}",
                        "name_en": "E2E Test Product",
                        "name_bn": "ই২ই পণ্য",
                        "buy_price": "100.00",
                        "sell_price": "150.00",
                        "vat_rate_pct": "15.0",
                        "stock_quantity": 100,
                    },
                    headers=auth,
                )
                assert product.status_code == 201, product.text
                product_id = product.json()["id"]

                punch = await client.post(
                    "/v1/tenant/pos/offline-punch",
                    json=[
                        {
                            "id": str(uuid4()),
                            "orderNumber": "POS-E2E-001",
                            "total": 172.50,
                            "subtotal": 150.00,
                            "taxAmount": 22.50,
                            "customerName": "John Doe",
                            "customerPhone": "01700000001",
                            "items": [
                                {
                                    "productId": product_id,
                                    "productName": "E2E Test Product",
                                    "quantity": 1,
                                    "unitPrice": 150.00,
                                    "vatRatePct": 15.0,
                                    "vatAmount": 22.50,
                                }
                            ],
                            "createdAt": "2026-04-21T00:00:00Z",
                        }
                    ],
                    headers=auth,
                )
                assert punch.status_code == 200, punch.text
                assert len(punch.json()["synced_local_ids"]) == 1

                got = await client.get(f"/v1/tenant/products/{product_id}", headers=auth)
                assert got.status_code == 200, got.text
                assert Decimal(str(got.json()["stock_quantity"])) == 99

                invoices = await client.get("/v1/tenant/invoices", headers=auth)
                assert invoices.status_code == 200, invoices.text
                body = invoices.json()
                rows = body["items"] if isinstance(body, dict) else body
                invoice = next((i for i in rows if i["invoice_no"] == "POS-E2E-001"), None)
                assert invoice is not None, rows
                assert Decimal(str(invoice["total_amount"])) == Decimal("172.50")

                receipt = await client.get(f"/v1/tenant/receipts/{invoice['id']}", headers=auth)
                assert receipt.status_code == 200, receipt.text
    finally:
        await drop_tenant(dsn, seeded["tenant_id"])


async def test_late_sale_date_and_repeated_order_number(live_settings):
    """A late sale keeps its own date, and two tills' sales with one number both sync, once each."""
    from main import app

    dsn = _migrate_dsn()
    seeded = await seed_demo(dsn)
    sold_on = shop_today() - timedelta(days=49)
    try:
        async with app.router.lifespan_context(app):
            async with AsyncClient(
                transport=ASGITransport(app=app), base_url=f"http://{seeded['subdomain']}.localhost"
            ) as client:
                login = await client.post(
                    "/v1/tenant/auth/login",
                    json={"username": seeded["username"], "password": seeded["password"]},
                )
                auth = {"Authorization": f"Bearer {login.json()['access_token']}"}
                product = await client.post(
                    "/v1/tenant/products",
                    json={"sku": "LATE", "name_en": "Late", "name_bn": "Late", "buy_price": "5",
                          "sell_price": "10", "stock_quantity": 10},
                    headers=auth,
                )
                assert product.status_code == 201, product.text

                def order():
                    return {
                        "id": str(uuid4()),
                        "orderNumber": "ORD-123456",
                        "total": "10.00",
                        "subtotal": "10.00",
                        "amount_paid": "10.00",
                        # 00:30 in Bangladesh is still the day before in UTC.
                        "createdAt": f"{sold_on.isoformat()}T00:30:00",
                        "items": [{"productId": product.json()["id"], "productName": "Late",
                                   "quantity": 1, "unitPrice": "10.00"}],
                    }

                batch = [order(), order()]
                for _ in range(2):  # the second round is a replay
                    punch = await client.post("/v1/tenant/pos/offline-punch", json=batch, headers=auth)
                    assert punch.status_code == 200, punch.text
                    assert punch.json()["rejected"] == []
                    assert len(punch.json()["synced_local_ids"]) == 2
                    known = punch.json()["server_ids"]
                    assert set(known) == {o["id"] for o in batch}

                rows = (await client.get("/v1/tenant/invoices", headers=auth)).json()
                assert len(rows) == 2
                assert set(known.values()) == {r["id"] for r in rows}
                numbers = {r["invoice_no"] for r in rows}
                assert len(numbers) == 2 and "ORD-123456" in numbers
                for r in rows:
                    made = datetime.fromisoformat(r["created_at"]).astimezone(SHOP_TZ)
                    assert made.date() == sold_on

                register = await client.get(
                    "/v1/tenant/reports/vat-register",
                    params={"start_date": sold_on.isoformat(), "end_date": sold_on.isoformat()},
                    headers=auth,
                )
                assert {line["invoice_no"] for line in register.json()["lines"]} == numbers
                late = next(r for r in rows if r["invoice_no"] == "ORD-123456")
                receipt = await client.get(f"/v1/tenant/receipts/{late['id']}", headers=auth)
                assert f"{sold_on.isoformat()} 00:30" in receipt.text
                left = await client.get(f"/v1/tenant/products/{product.json()['id']}", headers=auth)
                assert Decimal(str(left.json()["stock_quantity"])) == 8
    finally:
        await drop_tenant(dsn, seeded["tenant_id"])


@asynccontextmanager
async def _signed_in(app, seeded):
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url=f"http://{seeded['subdomain']}.localhost"
    ) as client:
        login = await client.post(
            "/v1/tenant/auth/login", json={"username": seeded["username"], "password": seeded["password"]})
        client.headers["Authorization"] = f"Bearer {login.json()['access_token']}"
        yield client


async def _ok(answer):
    assert answer.status_code in (200, 201), answer.text
    return answer.json()


async def _new_product(client, sku, unit, stock):
    return (await _ok(await client.post("/v1/tenant/products", json={
        "sku": sku, "name_en": sku, "name_bn": sku, "unit": unit, "buy_price": "60", "sell_price": "89.50",
        "vat_rate_pct": "15", "stock_quantity": stock})))["id"]


def _weighed_order(product_id, quantity, subtotal, vat):
    return {
        "id": str(uuid4()), "orderNumber": f"W-{uuid4().hex[:8]}", "subtotal": subtotal, "taxAmount": vat,
        "total": str(Decimal(subtotal) + Decimal(vat)),
        "items": [{"productId": product_id, "productName": "x", "quantity": quantity, "unitPrice": "89.50",
                   "vatRatePct": "15", "vatAmount": vat}],
    }


async def test_weighed_goods_sell_print_and_come_back_in_part(live_settings):
    from main import app

    dsn = _migrate_dsn()
    seeded = await seed_demo(dsn)
    try:
        async with app.router.lifespan_context(app), _signed_in(app, seeded) as client:
            rice = await _new_product(client, "RICE", "Kg", "10.5")
            pen = await _new_product(client, "PEN", "pcs", "10")
            sync = await _ok(await client.get("/v1/tenant/pos/sync"))
            assert {p["sku"]: p["allow_decimal"] for p in sync["products"] if p["sku"] in ("RICE", "PEN")} == {
                "RICE": True, "PEN": False}
            assert all("reorder_level" in p for p in sync["products"])

            # A piece cannot be cut. That order is refused by itself, the others are saved.
            sold = _weighed_order(rice, 1.5, "134.25", "20.14")
            small = _weighed_order(rice, "0.333", "29.80", "4.47")
            pens = _weighed_order(pen, 2, "179.00", "26.85")
            cut, thin = _weighed_order(pen, "1.5", "134.25", "20.14"), _weighed_order(rice, "1.0005", "89.54", "13.43")
            punch = await _ok(await client.post("/v1/tenant/pos/offline-punch", json=[sold, cut, small, thin, pens]))
            assert punch["synced_local_ids"] == [sold["id"], small["id"], pens["id"]]
            assert [r["local_id"] for r in punch["rejected"]] == [cut["id"], thin["id"]]
            assert "whole number" in punch["rejected"][0]["error"][0]["msg"]
            assert "3 decimals" in punch["rejected"][1]["error"][0]["msg"]

            rows = {r["invoice_no"]: r for r in await _ok(await client.get("/v1/tenant/invoices"))}
            sale, light, pieces = (rows[o["orderNumber"]] for o in (sold, small, pens))
            assert Decimal(light["total_amount"]) == Decimal("34.27")

            # The same line on a web invoice costs the same.
            web = await _ok(await client.post("/v1/tenant/invoices", json={"invoice_no": "WEB-1", "lines": [
                {"product_id": rice, "description": "x", "qty": "0.333", "unit_price": "89.50", "vat_rate_pct": "15"}]}))
            assert Decimal(web["total_amount"]) == Decimal("34.27")

            for invoice, printed in ((sale, "1.5"), (light, "0.333"), (pieces, "2")):
                receipt = await client.get(f"/v1/tenant/receipts/{invoice['id']}")
                [line] = [text for text in receipt.text.splitlines() if text.startswith(("RICE", "PEN"))]
                assert line.split()[1] == printed
                for paper in (f"receipts/{invoice['id']}/pdf", f"invoices/{invoice['id']}/mushak"):
                    assert (await client.get(f"/v1/tenant/{paper}")).content.startswith(b"%PDF")

            async def back(invoice, product, qty):
                return await client.post("/v1/tenant/invoices/returns", json={
                    "invoice_id": invoice["id"], "reason": "x", "items": [{"product_id": product, "qty": qty}]})

            note = await _ok(await back(sale, rice, "0.5"))
            assert Decimal(note["total_adjustment"]) == Decimal("51.46")
            assert (await back(pieces, pen, "0.5")).status_code == 422
            assert Decimal((await _ok(await back(sale, rice, "1")))["total_adjustment"]) == Decimal("102.93")
            left = await _ok(await client.get(f"/v1/tenant/invoices/{sale['id']}"))
            assert Decimal(left["total_amount"]) == 0
            assert Decimal((await _ok(await client.get(f"/v1/tenant/products/{rice}")))["stock_quantity"]) == Decimal("10.167")
    finally:
        await drop_tenant(dsn, seeded["tenant_id"])


async def test_every_route_with_a_quantity_follows_the_unit(live_settings):
    from main import app

    dsn = _migrate_dsn()
    seeded = await seed_demo(dsn)
    try:
        async with app.router.lifespan_context(app), _signed_in(app, seeded) as client:
            rice = await _new_product(client, "RICE", "kg", "10")
            pen = await _new_product(client, "PEN", "pcs", "10")
            other = (await _ok(await client.post("/v1/tenant/branches", json={"name": "B2", "code": "B2"})))["id"]
            supplier = (await _ok(await client.post(
                "/v1/tenant/suppliers", json={"code": "S1", "name_en": "S1"})))["id"]

            def order(product, qty):
                return client.post("/v1/tenant/procurement/po", json={
                    "supplier_id": supplier, "po_no": f"PO-{uuid4().hex[:8]}",
                    "lines": [{"product_id": product, "qty": qty, "unit_cost": "60"}]})

            def invoice(product, qty):
                return client.post("/v1/tenant/invoices", json={"invoice_no": uuid4().hex[:8], "lines": [
                    {"product_id": product, "description": "x", "qty": qty, "unit_price": "10"}]})

            def stock(path, **extra):
                return lambda product, qty: client.post(f"/v1/tenant/inventory/{path}", json={
                    "sku": "RICE" if product == rice else "PEN", "qty": qty, **extra})

            received = {}
            for product, qty in ((rice, "2.5"), (pen, "2")):
                received[product] = (await _ok(await order(product, qty)))["id"]
                await _ok(await client.post(f"/v1/tenant/procurement/po/{received[product]}/receive"))

            def send_back(product, qty):
                return client.post("/v1/tenant/suppliers/returns", json={
                    "po_id": received[product], "reason": "x", "items": [{"product_id": product, "qty": qty}]})

            routes = {
                "order": order, "invoice": invoice, "receive": stock("receive", unit_cost="60"),
                "adjust": stock("adjust"), "transfer": stock("transfer", to_branch_id=other), "send back": send_back,
            }
            for name, send in routes.items():
                for product, qty in ((pen, "1.5"), (rice, "1.0005")):
                    refused = await send(product, qty)
                    assert refused.status_code == 422, f"{name} {qty}: {refused.text}"
                    assert isinstance(refused.json()["detail"], str)
                for product, qty in ((pen, "1.000"), (rice, "1.125")):
                    await _ok(await send(product, qty))

            # A line without a product has no unit, such as 1.5 hours of repair.
            await _ok(await invoice(None, "1.5"))

            # Editing a product: the stock it ends with must fit the unit it ends with.
            url = "/v1/tenant/products"
            for sku, unit, body, status in (
                ("P1", "pcs", {"stock_quantity": "1.5"}, 422), ("P2", "pcs", {"stock_quantity": "1.5", "unit": "kg"}, 200),
                ("P3", "kg", {"stock_quantity": "2.75"}, 200), ("P4", "kg", {"unit": "pcs"}, 422),
                ("P5", "kg", {"unit": "pcs", "stock_quantity": "2"}, 200), ("P6", "kg", {"unit": "pcs", "name_en": "x"}, 422),
                ("P7", "kg", {"name_en": "x"}, 200),
            ):
                made = await _new_product(client, sku, unit, "2.5" if unit == "kg" else "2")
                answer = await client.patch(f"{url}/{made}", json=body)
                assert answer.status_code == status, f"{sku}: {answer.text}"
            assert (await client.post(url, json={
                "sku": "P8", "name_en": "x", "name_bn": "x", "stock_quantity": "0.5"})).status_code == 422
    finally:
        await drop_tenant(dsn, seeded["tenant_id"])


async def test_a_sale_belongs_to_the_one_who_made_it(live_settings):
    """Another cashier may sync the till. An unknown or malformed seller falls back to whoever syncs."""
    from main import app

    dsn = _migrate_dsn()
    seeded, other = await seed_demo(dsn), await seed_demo(dsn)
    conn = await asyncpg.connect(dsn)
    try:
        async with app.router.lifespan_context(app):
            async with _signed_in(app, seeded) as client:
                product_id = await _new_product(client, "SOLD", "pcs", 10)
                find = "SELECT id FROM tenant_data.staff WHERE tenant_id = $1"
                me = await conn.fetchval(find, seeded["tenant_id"])
                stranger = await conn.fetchval(find, other["tenant_id"])
                seller = await conn.fetchval(
                    """
                    INSERT INTO tenant_data.staff (tenant_id, username, password_hash, full_name, role)
                    VALUES ($1, 'till2', 'x', 'Till 2', 'cashier') RETURNING id
                    """,
                    seeded["tenant_id"],
                )
                batch = [
                    {**_weighed_order(product_id, 1, "89.50", "13.43"), "soldBy": sold_by, "amountPaid": "102.93"}
                    for sold_by in (str(seller), str(stranger), "cashier-1", None)
                ]
                punch = await _ok(await client.post("/v1/tenant/pos/offline-punch", json=batch))
                assert punch["rejected"] == []
                saved = []
                for order in batch:
                    invoice = await conn.fetchrow(
                        "SELECT id, created_by FROM tenant_data.invoices WHERE source_order_id = $1", order["id"])
                    booked = await conn.fetch(
                        "SELECT DISTINCT created_by FROM tenant_data.ledger_entries WHERE reference_id = $1",
                        invoice["id"])
                    assert [row["created_by"] for row in booked] == [invoice["created_by"]]
                    saved.append(invoice["created_by"])
                assert saved == [seller, me, me, me]
    finally:
        await conn.close()
        await drop_tenant(dsn, seeded["tenant_id"])
        await drop_tenant(dsn, other["tenant_id"])


async def test_sync_reports_cancelled_till_sales(live_settings):
    """A till learns that a sale it sent was cancelled, from a whole download and from a delta."""
    from main import app

    dsn = _migrate_dsn()
    seeded = await seed_demo(dsn)
    try:
        async with app.router.lifespan_context(app):
            async with _signed_in(app, seeded) as client:
                product = await _new_product(client, "VOID", "piece", 10)
                customer = (await _ok(await client.post("/v1/tenant/customers", json={"code": "CR", "name_en": "Credit", "name_bn": "Credit"})))["id"]
                order = {
                    "id": str(uuid4()), "orderNumber": "VOID-1", "customerId": customer,
                    "subtotal": "10.00", "total": "10.00", "amount_paid": "0",
                    "items": [{"productId": product, "productName": "x", "quantity": 1, "unitPrice": "10.00"}],
                }
                punch = await _ok(await client.post("/v1/tenant/pos/offline-punch", json=[order]))
                invoice = punch["server_ids"][order["id"]]
                before = await _ok(await client.get("/v1/tenant/pos/sync"))
                assert before["cancelled_invoices"] == []

                await _ok(await client.post(f"/v1/tenant/invoices/{invoice}/cancel"))

                for params in ({}, {"since": before["server_time"]}):
                    after = await _ok(await client.get("/v1/tenant/pos/sync", params=params))
                    assert after["cancelled_invoices"] == [invoice]
    finally:
        await drop_tenant(dsn, seeded["tenant_id"])
