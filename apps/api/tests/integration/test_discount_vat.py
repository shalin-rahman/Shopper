"""VAT after the bill discount (D44): a new till, an old one, and returns of both."""

from __future__ import annotations

import os
from decimal import Decimal

import pytest

from scripts.check_books import check_shop
from tests.integration.test_invoice_money import INVOICES
from tests.integration.test_pos_e2e import live_settings  # noqa: F401
from tests.integration.test_sale_integrity import _order, _product, _sell, shop  # noqa: F401

pytestmark = pytest.mark.skipif(
    not (
        os.getenv("INTEGRATION_TEST") == "1"
        and os.getenv("MIGRATE_DATABASE_URL")
        and os.getenv("DATABASE_URL")
    ),
    reason="Set INTEGRATION_TEST=1, MIGRATE_DATABASE_URL and DATABASE_URL to run the discount checks",
)

D = Decimal


async def _register(db, tenant):
    return tuple(await db.fetchrow(
        "SELECT SUM(taxable_value), SUM(vat_amount), SUM(total_amount)"
        " FROM tenant_data.vat_sales_register_lines WHERE tenant_id = $1", tenant))


# Two of 89.90 with 10 off. A new till: VAT 7.5% of 169.80. An old one: of 179.80, as the customer paid.
@pytest.mark.parametrize("extra, vat, total, share, value", [
    ({"vatAfterDiscount": True}, "12.74", "182.54", D("10.00"), "169.80"),
    ({}, "13.48", "183.28", None, "179.80"),
])
async def test_a_till_sale_with_a_discount_and_its_returns(shop, extra, vat, total, share, value):  # noqa: F811
    client, db, tenant = shop
    product = await _product(client)
    order = _order(product, qty=2, total=total, paid=total, vat=vat) | {"discount": "10"} | extra
    sale = await _sell(client, db, order)

    assert (sale["total_amount"], sale["total_vat"], sale["discount"]) == (D(total), D(vat), D("10"))
    assert await db.fetchval("SELECT discount_share FROM tenant_data.invoice_lines WHERE invoice_id = $1",
                             sale["id"]) == share
    assert await _register(db, tenant) == (D(value), D(vat), D(total))
    assert await check_shop(db, tenant) == []

    body = {"invoice_id": str(sale["id"]), "reason": "x", "items": [{"product_id": product, "qty": "1"}]}
    assert (await client.post(f"{INVOICES}/returns", json=body)).status_code == 201
    assert (await _register(db, tenant))[1] == D(vat) / 2
    assert await check_shop(db, tenant) == []

    assert (await client.post(f"{INVOICES}/returns", json=body)).status_code == 201
    assert await _register(db, tenant) == (0, 0, 0)
    assert await check_shop(db, tenant) == []
