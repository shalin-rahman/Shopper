"""Editing a stock-in or write-off must not change more than what was edited (V49)."""
import os
from decimal import Decimal
from uuid import uuid4

import pytest

from scripts.check_books import check_shop
from tests.integration.test_pos_e2e import live_settings  # noqa: F401
from tests.integration.test_repeated_requests import T, _made
from tests.integration.test_sale_integrity import _product, shop  # noqa: F401

pytestmark = pytest.mark.skipif(
    not (os.getenv("INTEGRATION_TEST") == "1"), reason="INTEGRATION_TEST=1 and a scratch database are needed",
)


async def _edit(client, change, **body):
    edited = await client.patch(f"{T}/inventory/changes/{change}",
                                json={"reason": "Typed wrong", "request_id": str(uuid4()), **body})
    assert edited.status_code == 201, edited.text
    return edited.json()["id"]


async def _layers(db, product):
    return [tuple(r) for r in await db.fetch(
        "SELECT batch_no, expiry_date, quantity_remaining, unit_cost FROM tenant_data.cost_layers"
        " WHERE product_id = $1::uuid AND quantity_remaining > 0 ORDER BY batch_no NULLS LAST", product)]


async def _stock_in(client, **body):
    return (await _made(client, "/inventory/receive", {"sku": "A", "request_id": str(uuid4()), **body}))["id"]


async def _paid_from(db, ref_id):
    """The money accounts a stock-in was paid from, with the amounts."""
    return {r["account_code"]: r["credit"] for r in await db.fetch(
        "SELECT account_code, sum(credit) AS credit FROM tenant_data.ledger_entries"
        " WHERE reference_type = 'stock_in' AND reference_id = $1::uuid AND credit > 0"
        " AND account_code NOT IN ('1200', '5100') GROUP BY account_code", ref_id)}


async def test_a_note_on_a_write_off_leaves_stock_batch_and_loss_alone(shop):  # noqa: F811
    client, db, tenant_id = shop
    product = await _product(client)
    await _stock_in(client, qty="10", unit_cost="70", batch_no="B1", expiry_date="2030-01-01")
    written = (await _made(client, "/inventory/adjust", {
        "sku": "A", "qty": "4", "type": "damage", "request_id": str(uuid4())}))["id"]
    before = await _layers(db, product)
    new = await _edit(client, written, notes="Dropped")
    assert await _layers(db, product) == before
    row = await db.fetchrow(
        "SELECT notes, unit_cost FROM tenant_data.stock_transactions WHERE id = $1::uuid", new)
    assert (row["notes"], row["unit_cost"]) == ("Dropped", Decimal("70"))
    assert await check_shop(db, tenant_id) == []
    # A later change of quantity takes stock again.
    await _edit(client, new, qty="2")
    assert await db.fetchval(
        "SELECT sum(quantity_remaining) FROM tenant_data.cost_layers WHERE product_id = $1::uuid", product) == 1008
    assert await check_shop(db, tenant_id) == []


@pytest.mark.parametrize("closed", [False, True])
async def test_an_edited_stock_in_keeps_the_account_it_was_paid_from(shop, closed):  # noqa: F811
    client, db, tenant_id = shop
    await _product(client)
    await _made(client, "/accounts/banks", {"name": "First"})
    second = await _made(client, "/accounts/banks", {"name": "Second"})
    # 3 x 33.335 pays 100.01 for goods worth 100.005, so the journal also has a rounding line.
    added = await _stock_in(client, qty="3", unit_cost="33.335", paid_by="bank", bank_account_id=second["id"])
    was = await _paid_from(db, added)
    assert list(was) == [second["account_code"]]
    if closed:
        off = await client.put(f"{T}/accounts/banks/{second['id']}", json={"name": "Second", "is_active": False})
        assert off.status_code == 200, off.text
    new = await _edit(client, added, notes="Invoice 7")
    assert await _paid_from(db, new) == was
    assert await check_shop(db, tenant_id) == []


async def test_an_edited_delivery_in_packs_keeps_the_pack_price(shop):  # noqa: F811
    client, db, tenant_id = shop
    product = await _product(client)
    pack = await _made(client, f"/products/{product}/packs", {"name_en": "box", "factor": "12"})
    await _made(client, "/accounts/banks", {"name": "First"})
    added = await _stock_in(client, pack_id=pack["id"], pack_qty="100", pack_cost="100", paid_by="bank")
    assert await _paid_from(db, added) == {"1001": Decimal("10000")}
    # The web form sends the quantity and cost again, unchanged.
    same = await _edit(client, added, qty="1200", unit_cost="8.3333", notes="Checked")
    assert await _paid_from(db, same) == {"1001": Decimal("10000")}
    fewer = await _edit(client, same, qty="600", unit_cost="8.3333")
    assert await _paid_from(db, fewer) == {"1001": Decimal("5000")}
    # A new cost is the price from then on.
    priced = await _edit(client, fewer, unit_cost="9")
    assert await _paid_from(db, priced) == {"1001": Decimal("5400")}
    assert await check_shop(db, tenant_id) == []


async def test_a_changed_write_off_quantity_goes_back_to_the_batch_it_came_from(shop):  # noqa: F811
    client, db, tenant_id = shop
    product = await _product(client)
    await db.execute("UPDATE tenant_data.cost_layers SET quantity_remaining = 0 WHERE product_id = $1::uuid", product)
    await _stock_in(client, qty="10", unit_cost="70", batch_no="B1", expiry_date="2030-01-01")
    await _stock_in(client, qty="10", unit_cost="80", batch_no="B2", expiry_date="2031-01-01")
    written = (await _made(client, "/inventory/adjust", {
        "sku": "A", "qty": "4", "type": "damage", "request_id": str(uuid4())}))["id"]
    # A note first: the record of what was taken must survive it.
    noted = await _edit(client, written, notes="Dropped")
    await _edit(client, noted, qty="2")
    assert [(r[0], str(r[1]), r[2], r[3]) for r in await _layers(db, product)] == [
        ("B1", "2030-01-01", 8, 70), ("B2", "2031-01-01", 10, 80)]
