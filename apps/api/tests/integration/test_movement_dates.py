"""A stock movement of a sale is dated like the sale, not like the moment it was written."""

from __future__ import annotations

import os
from datetime import datetime, time, timedelta, timezone

import pytest

from core.clock import shop_today
from tests.integration.test_mushak_621 import D, T, _book
from tests.integration.test_pos_e2e import live_settings  # noqa: F401
from tests.integration.test_sale_integrity import _order, _product, _sell, shop  # noqa: F401

pytestmark = pytest.mark.skipif(
    not (
        os.getenv("INTEGRATION_TEST") == "1"
        and os.getenv("MIGRATE_DATABASE_URL")
        and os.getenv("DATABASE_URL")
    ),
    reason="Set INTEGRATION_TEST=1, MIGRATE_DATABASE_URL and DATABASE_URL to run the movement date checks",
)


def _ago(days: int) -> datetime:
    return datetime.combine(shop_today() - timedelta(days=days), time(6), tzinfo=timezone.utc)


async def _sold(client, day) -> list:
    return [D(line["sold_qty"]) for line in (await _book(client, day))["lines"] if line["sold_qty"] is not None]


async def test_a_till_sale_synced_late_is_in_the_day_it_was_made(shop):  # noqa: F811
    client, db, _ = shop
    product = await _product(client)
    await _sell(client, db, _order(product, qty=2) | {"createdAt": _ago(3).isoformat()})

    assert await _sold(client, _ago(3).date()) == [2]
    assert await _sold(client, shop_today()) == []


async def test_a_corrected_invoice_stays_in_its_own_day(shop):  # noqa: F811
    client, db, _ = shop
    product = await _product(client)
    sale = await _sell(client, db, _order(product, qty=2) | {"createdAt": _ago(3).isoformat()})
    got = await client.post(f"{T}/invoices/{sale['id']}/replace", json={
        "reason": "wrong quantity", "request_id": "11111111-1111-1111-1111-111111111111",
        "lines": [{"product_id": product, "description": "A", "qty": "5", "unit_price": "89.90"}]})
    assert got.status_code == 201, got.text

    assert await _sold(client, _ago(3).date()) == [2, -2, 5]
    assert await _sold(client, shop_today()) == []
