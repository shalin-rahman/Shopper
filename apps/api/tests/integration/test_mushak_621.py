"""Mushak 6.2.1: the purchase and sale book of each product, checked against the stock."""

from __future__ import annotations

import io
import os
from datetime import timedelta
from decimal import Decimal

import openpyxl
import pytest

from core.clock import shop_today
from tests.integration.test_pos_e2e import live_settings  # noqa: F401
from tests.integration.test_purchase_vat import _part, _registered
from tests.integration.test_repeated_requests import _made, _supplier
from tests.integration.test_sale_integrity import _order, _product, _sell, shop  # noqa: F401

pytestmark = pytest.mark.skipif(
    not (
        os.getenv("INTEGRATION_TEST") == "1"
        and os.getenv("MIGRATE_DATABASE_URL")
        and os.getenv("DATABASE_URL")
    ),
    reason="Set INTEGRATION_TEST=1, MIGRATE_DATABASE_URL and DATABASE_URL to run the purchase and sale book checks",
)

T = "/v1/tenant"
D = Decimal


async def _book(client, start, end=None, **params):
    got = await client.get(f"{T}/reports/mushak-6-2-1", params={
        "date_from": str(start), "date_to": str(end or start), **params})
    assert got.status_code == 200, got.text
    return got if params else got.json()


async def test_the_book_agrees_with_stock(shop):  # noqa: F811
    client, db, tenant = shop
    await _registered(client)
    product = await _product(client)  # 1000 pieces in hand, at 50.
    order = await _order_po(client, product)
    po = order["id"]
    await _part(client, order, "10", vat_rate="15")
    sale = await _sell(client, db, _order(product, qty=2, paid="193.28"))
    body = {"invoice_id": str(sale["id"]), "reason": "x", "items": [{"product_id": product, "qty": "1"}]}
    assert (await client.post(f"{T}/invoices/returns", json=body)).status_code == 201
    back = await client.post(f"{T}/suppliers/returns", json={
        "po_id": po, "reason": "x", "items": [{"product_id": product, "qty": "3"}]})
    assert back.status_code in (200, 201), back.text
    await _made(client, "/inventory/adjust", {"sku": "A", "qty": "4", "type": "damage"})

    on_hand = await db.fetchval("SELECT stock_quantity FROM tenant_data.products WHERE id = $1", product)
    worth = await db.fetchval(
        "SELECT SUM(quantity_remaining * unit_cost) FROM tenant_data.cost_layers WHERE product_id = $1", product)

    today = shop_today()
    lines = (await _book(client, today))["lines"]
    last = lines[-1]
    assert (D(last["closing_qty"]), D(last["closing_value"])) == (on_hand, worth)
    bought = [line for line in lines if line["purchase_qty"] is not None]
    sold = [line for line in lines if line["sold_qty"] is not None]
    assert [(D(l["purchase_qty"]), D(l["purchase_value"]), l["seller_name"]) for l in bought] == [
        (10, 500, "S1"), (-3, -150, "S1")]
    assert bought[0]["purchase_invoice_no"]
    assert [(D(l["sold_qty"]), l["sales_invoice_no"] == sale["invoice_no"]) for l in sold] == [
        (2, True), (-1, True)]
    assert D(sold[0]["taxable_value"]) == D("179.80")
    assert sum(D(l["vat_amount"]) for l in sold) == D("6.74")
    for line in lines:
        assert D(line["total_qty"]) == D(line["opening_qty"]) + D(line["purchase_qty"] or 0)

    # The next day opens with what this one closed with.
    after = (await _book(client, today + timedelta(days=1)))["lines"]
    assert [(D(l["opening_qty"]), D(l["opening_value"]), D(l["closing_qty"])) for l in after] == [
        (on_hand, worth, on_hand)]

    for lang in ("en", "bn"):
        file = await _book(client, today, format="xlsx", lang=lang)
        sheet = openpyxl.load_workbook(io.BytesIO(file.content)).worksheets[0]
        assert sheet.max_row == len(lines) + 1
        assert (await _book(client, today, format="pdf", lang=lang)).content.startswith(b"%PDF")


async def _order_po(client, product):
    return await _made(client, "/procurement/po", {
        "supplier_id": await _supplier(client), "po_no": "PO-621",
        "lines": [{"product_id": product, "qty": "10", "unit_cost": "50"}]})
