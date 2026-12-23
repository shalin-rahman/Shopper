"""Returns, small change and simultaneous till syncs on the scratch database."""

from __future__ import annotations

import asyncio
import os
from decimal import Decimal
from uuid import UUID, uuid4

import asyncpg
import pytest
from httpx import ASGITransport, AsyncClient

from tests.integration.seed import drop_tenant, seed_demo
from tests.integration.test_pos_e2e import _migrate_dsn, live_settings  # noqa: F401

pytestmark = pytest.mark.skipif(
    not (
        os.getenv("INTEGRATION_TEST") == "1"
        and os.getenv("MIGRATE_DATABASE_URL")
        and os.getenv("DATABASE_URL")
    ),
    reason="Set INTEGRATION_TEST=1, MIGRATE_DATABASE_URL and DATABASE_URL to run the sale checks",
)


@pytest.fixture
async def shop(live_settings):  # noqa: F811
    from main import app

    dsn = _migrate_dsn()
    seeded = await seed_demo(dsn)
    db = await asyncpg.connect(dsn)
    try:
        async with app.router.lifespan_context(app):
            async with AsyncClient(
                transport=ASGITransport(app=app),
                base_url=f"http://{seeded['subdomain']}.localhost",
                timeout=60,
            ) as client:
                login = await client.post(
                    "/v1/tenant/auth/login",
                    json={"username": seeded["username"], "password": seeded["password"]},
                )
                client.headers["Authorization"] = f"Bearer {login.json()['access_token']}"
                yield client, db, UUID(str(seeded["tenant_id"]))
    finally:
        await db.close()
        await drop_tenant(dsn, seeded["tenant_id"])


async def _product(client, sku="A"):
    made = await client.post(
        "/v1/tenant/products",
        json={"sku": sku, "name_en": sku, "name_bn": sku, "buy_price": "50", "sell_price": "89.90",
              "vat_rate_pct": "7.5", "stock_quantity": 1000},
    )
    assert made.status_code == 201, made.text
    return made.json()["id"]


def _order(product_id, qty=1, total=None, paid=None, vat=None):
    """89.90 at 7.5% is 6.7425 VAT, which the till rounds to 6.74."""
    subtotal = Decimal("89.90") * qty
    vat = Decimal(vat) if vat else (subtotal * Decimal("0.075")).quantize(Decimal("0.01"))
    return {
        "id": str(uuid4()), "orderNumber": uuid4().hex[:12],
        "subtotal": str(subtotal), "taxAmount": str(vat), "total": total or str(subtotal + vat),
        "amountPaid": paid,
        "items": [{"productId": product_id, "productName": "A", "quantity": qty,
                   "unitPrice": "89.90", "vatRatePct": 7.5, "vatAmount": str(vat)}],
    }


async def _sell(client, db, order):
    punch = await client.post("/v1/tenant/pos/offline-punch", json=[order])
    assert punch.json()["rejected"] == [], punch.text
    return await db.fetchrow("SELECT * FROM tenant_data.invoices WHERE source_order_id = $1", order["id"])


async def _return(client, invoice_id, product_id, qty):
    back = await client.post(
        "/v1/tenant/invoices/returns",
        json={"invoice_id": str(invoice_id), "reason": "x", "items": [{"product_id": product_id, "qty": qty}]},
    )
    assert back.status_code == 201, back.text


@pytest.mark.parametrize("total", [None, "96.65", "96.63"])
async def test_full_return_of_a_till_sale_ends_at_zero(shop, total):
    client, db, _ = shop
    product = await _product(client)
    sale = await _sell(client, db, _order(product, total=total))

    await _return(client, sale["id"], product, "1")

    after = await db.fetchrow("SELECT total_amount, balance_due FROM tenant_data.invoices WHERE id = $1", sale["id"])
    assert (after["total_amount"], after["balance_due"]) == (0, 0)


async def test_returns_in_parts_give_back_exactly_what_was_sold(shop):
    client, db, _ = shop
    product = await _product(client)
    sale = await _sell(client, db, _order(product, qty=3, paid="289.93"))

    for _ in range(3):
        await _return(client, sale["id"], product, "1")

    assert await db.fetchval("SELECT total_amount FROM tenant_data.invoices WHERE id = $1", sale["id"]) == 0
    back = await db.fetchrow(
        "SELECT SUM(taxable_amount) AS taxable, SUM(vat_amount) AS vat"
        " FROM tenant_data.credit_note_lines WHERE invoice_id = $1", sale["id"])
    assert (back["taxable"], back["vat"]) == (Decimal("269.70"), Decimal("20.23"))


async def test_web_invoice_is_in_whole_paisa_and_names_the_seller(shop):
    client, db, tenant_id = shop
    product = await _product(client)
    made = await client.post(
        "/v1/tenant/invoices",
        json={"invoice_no": "W1", "lines": [{"product_id": product, "description": "A", "qty": "1",
                                             "unit_price": "89.90", "vat_rate_pct": "7.5"}]},
    )
    assert made.status_code == 201, made.text
    assert Decimal(made.json()["total_amount"]) == Decimal("96.64")

    till = await _sell(client, db, _order(product))
    sellers = await db.fetch(
        "SELECT i.created_by, s.id FROM tenant_data.invoices i"
        " JOIN tenant_data.staff s ON s.id = i.created_by AND s.tenant_id = i.tenant_id"
        " WHERE i.tenant_id = $1 AND i.id = ANY($2::uuid[])",
        tenant_id, [UUID(made.json()["id"]), till["id"]])
    assert len(sellers) == 2


async def test_payment_clears_an_old_total_with_four_decimals(shop):
    from fastapi import HTTPException

    from services.payment_settlement import reserve_invoice_payment

    client, db, tenant_id = shop
    sale = await _sell(client, db, _order(await _product(client)))
    await db.execute(
        "UPDATE tenant_data.invoices SET total_amount = 96.6425, balance_due = 96.6425 WHERE id = $1", sale["id"])

    async with db.transaction():
        with pytest.raises(HTTPException):
            await reserve_invoice_payment(db, sale["id"], Decimal("96.65"), "BDT")
        await reserve_invoice_payment(db, sale["id"], Decimal("96.64"), "BDT")
    await db.execute(
        "INSERT INTO tenant_data.invoice_settlements"
        " (tenant_id, invoice_id, amount, payment_method, source, source_reference)"
        " VALUES ($1, $2, 96.64, 'cash', 'pos', 'old')", tenant_id, sale["id"])

    after = await db.fetchrow("SELECT status, balance_due FROM tenant_data.invoices WHERE id = $1", sale["id"])
    assert (after["status"], after["balance_due"]) == ("paid", 0)


async def test_two_tills_syncing_at_once_do_not_block_each_other(shop):
    client, _, _ = shop
    a, b = await _product(client, "A"), await _product(client, "B")
    for _ in range(10):
        batches = [[_order((a, b)[(n + start) % 2]) for n in range(20)] for start in (0, 1)]
        answers = await asyncio.gather(
            *(client.post("/v1/tenant/pos/offline-punch", json=batch) for batch in batches))
        assert [r.json()["rejected"] for r in answers] == [[], []]
