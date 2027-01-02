"""The warranty is copied to the sale line, so a later change of the product does not alter an old bill."""

from __future__ import annotations

import os

import pytest

from tests.integration.test_mushak_621 import T
from tests.integration.test_pos_e2e import live_settings  # noqa: F401
from tests.integration.test_sale_integrity import _order, _product, _sell, shop  # noqa: F401

pytestmark = pytest.mark.skipif(
    not (
        os.getenv("INTEGRATION_TEST") == "1"
        and os.getenv("MIGRATE_DATABASE_URL")
        and os.getenv("DATABASE_URL")
    ),
    reason="Set INTEGRATION_TEST=1, MIGRATE_DATABASE_URL and DATABASE_URL to run the warranty checks",
)


async def _warrant(client, product, months) -> None:
    got = await client.patch(f"{T}/products/{product}", json={"warranty_months": months})
    assert got.status_code == 200, got.text


async def _months(db, invoice) -> list:
    return [row["warranty_months"] for row in await db.fetch(
        "SELECT warranty_months FROM tenant_data.invoice_lines WHERE invoice_id = $1::uuid", str(invoice))]


async def _receipt(client, invoice) -> str:
    got = await client.get(f"{T}/receipts/{invoice}")
    assert got.status_code == 200, got.text
    return got.text


def _bill(product, **extra) -> dict:
    return {"lines": [{"product_id": product, "description": "Fan", "qty": "1", "unit_price": "89.90"}], **extra}


async def test_an_old_bill_and_its_correction_keep_the_warranty_they_were_sold_with(shop):  # noqa: F811
    client, db, _ = shop
    product, added = await _product(client), await _product(client, "B")
    await _warrant(client, product, 12)
    made = await client.post(f"{T}/invoices", json=_bill(product))
    assert made.status_code == 201, made.text
    invoice = made.json()["id"]
    assert (await client.post(f"{T}/invoices/{invoice}/issue")).status_code == 200

    await _warrant(client, product, 3)
    await _warrant(client, added, 6)
    assert await _months(db, invoice) == [12]
    assert "Warranty: 12 months, until " in await _receipt(client, invoice)

    lines = _bill(product)["lines"] + _bill(added)["lines"]
    fixed = await client.post(f"{T}/invoices/{invoice}/replace", json={
        "reason": "one more", "request_id": "11111111-1111-1111-1111-111111111111", "lines": lines})
    assert fixed.status_code == 201, fixed.text
    assert sorted(await _months(db, fixed.json()["id"])) == [6, 12]


async def test_an_offline_till_sale_keeps_what_the_till_printed(shop):  # noqa: F811
    client, db, _ = shop
    product = await _product(client)
    await _warrant(client, product, 12)
    synced = (await client.get(f"{T}/pos/sync")).json()["products"]
    assert [row["warranty_months"] for row in synced if row["id"] == product] == [12]

    async def sold(**line) -> list:
        order = _order(product)
        order["items"][0].update(line)
        return await _months(db, (await _sell(client, db, order))["id"])

    assert await sold() == [12]  # an older till does not send it
    assert await sold(warrantyMonths=24) == [24]
    assert await sold(warrantyMonths=0) == [0]
