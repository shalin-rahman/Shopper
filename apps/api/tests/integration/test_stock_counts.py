"""Low stock, stock counts and the cost of goods received without one (U8).

Needs the scratch database of the other integration tests (INTEGRATION_TEST=1).
"""

from __future__ import annotations

import asyncio
from uuid import UUID, uuid4

from tests.integration.test_ledger_purchases import D, T, _check_sources, _journals, pytestmark  # noqa: F401
from tests.integration.test_pos_e2e import live_settings  # noqa: F401
from tests.integration.test_repeated_requests import _branch, _made, _stock
from tests.integration.test_sale_integrity import _product, shop  # noqa: F401

COUNTS = "/inventory/counts"


async def _start(client) -> dict:
    return await _made(client, COUNTS, {})


async def _count(client, count_id, product_id, qty, expected=200) -> dict:
    got = await client.put(f"{T}{COUNTS}/{count_id}/lines", json={
        "lines": [{"product_id": product_id, "counted_qty": qty}]})
    assert got.status_code == expected, got.text
    return got.json()


async def _approve(client, count_id, expected=200):
    got = await client.post(f"{T}{COUNTS}/{count_id}/approve")
    assert got.status_code == expected, got.text
    return got.json()


async def _adjust(client, qty, sku="A"):
    await _made(client, "/inventory/adjust", {"sku": sku, "qty": qty})


def _line(count, product_id) -> dict:
    return next(line for line in count["lines"] if line["product_id"] == product_id)


async def test_low_stock_lists_products_at_or_under_their_level(shop):  # noqa: F811
    client, _, _ = shop
    low, fine = await _product(client, "A"), await _product(client, "B")
    await _product(client, "C")  # no level
    for product, level in ((low, "1200"), (fine, "10")):
        assert (await client.patch(f"{T}/products/{product}", json={"reorder_level": level})).status_code == 200
    [row] = (await client.get(f"{T}/inventory/low-stock")).json()
    assert row["product_id"] == low
    assert (D(row["quantity"]), D(row["reorder_level"]), D(row["suggested_qty"])) == (1000, 1200, 1400)

    # Each branch has its own stock: an empty one is short of everything with a level.
    branch = await _branch(client, "B2")
    rows = (await client.get(f"{T}/inventory/low-stock", headers={"X-Shopper-Branch": branch})).json()
    assert {r["product_id"]: D(r["suggested_qty"]) for r in rows} == {low: 2400, fine: 20}


async def test_a_count_writes_the_differences_and_posts_them(shop):  # noqa: F811
    client, db, tenant = shop
    short, over, same = [await _product(client, sku) for sku in "ABC"]
    count = await _start(client)
    assert count["status"] == "open" and len(count["lines"]) == 3
    assert D(_line(count, short)["snapshot_qty"]) == 1000 and _line(count, short)["counted_qty"] is None

    # Sold before the shelf is counted: allowed for.
    await _adjust(client, "10")
    count = await _count(client, count["id"], short, "985")
    assert (D(_line(count, short)["moved_qty"]), D(_line(count, short)["difference"])) == (-10, -5)
    await _count(client, count["id"], over, "1002")
    await _count(client, count["id"], same, "1000")
    # Sold after it is counted: stays sold.
    await _adjust(client, "2")

    done = await _approve(client, count["id"])
    assert done["status"] == "approved"
    assert await _stock(db, short) == 983
    assert await _stock(db, over) == 1002
    rows = await db.fetch(
        "SELECT product_id, transaction_type, quantity, unit_cost FROM tenant_data.stock_transactions"
        " WHERE tenant_id = $1 AND reason_code = 'count'", tenant)
    assert {(str(r["product_id"]), r["transaction_type"], r["quantity"], r["unit_cost"]) for r in rows} == {
        (short, "out", 5, 50), (over, "in", 2, 50)}
    journals = await _journals(db, tenant, "stock_out", "stock_in")
    assert {"1200": D("-250"), "5002": D("250")} in journals
    assert {"1200": D("100"), "5002": D("-100")} in journals
    await _check_sources(db, tenant)


async def test_approving_twice_counts_once(shop):  # noqa: F811
    client, db, _ = shop
    product = await _product(client)
    count = await _start(client)
    await _count(client, count["id"], product, "990")
    first, second = await asyncio.gather(_approve(client, count["id"]), _approve(client, count["id"]))
    assert first == second
    assert await _stock(db, product) == 990


async def test_only_one_open_count_in_a_branch_and_a_closed_one_is_not_changed(shop):  # noqa: F811
    client, db, _ = shop
    product = await _product(client)
    count = await _start(client)
    assert (await client.post(f"{T}{COUNTS}", json={})).status_code == 409
    await _count(client, count["id"], product, "1.5", expected=422)
    await _count(client, count["id"], str(uuid4()), "1", expected=404)
    assert (await client.post(f"{T}{COUNTS}/{count['id']}/cancel")).status_code == 200
    await _count(client, count["id"], product, "1", expected=409)
    await _approve(client, count["id"], expected=409)
    assert await _stock(db, product) == 1000
    again = await _start(client)
    [listed, old] = (await client.get(f"{T}{COUNTS}")).json()
    assert (listed["id"], old["status"]) == (again["id"], "cancelled")


async def test_a_count_that_would_leave_less_than_nothing_changes_nothing(shop):  # noqa: F811
    client, db, _ = shop
    first, second = await _product(client, "A"), await _product(client, "B")
    count = await _start(client)
    await _count(client, count["id"], first, "999")
    await _count(client, count["id"], second, "0")
    await _adjust(client, "1", "B")
    await _approve(client, count["id"], expected=409)
    assert await _stock(db, first) == 1000
    assert (await client.get(f"{T}{COUNTS}/{count['id']}")).json()["status"] == "open"


async def _bare(client, sku, **extra) -> str:
    """A product without stock, and so without an average cost."""
    return str((await _made(client, "/products", {"sku": sku, "name_en": sku, "name_bn": sku, **extra}))["id"])


async def _last_cost(db, product_id):
    return await db.fetchval(
        "SELECT unit_cost FROM tenant_data.stock_transactions WHERE product_id = $1"
        " ORDER BY created_at DESC LIMIT 1", UUID(product_id))


async def test_goods_without_a_cost_take_the_average_then_the_buy_price(shop):  # noqa: F811
    client, db, tenant = shop
    stocked = await _product(client)  # average 50
    await _made(client, "/inventory/receive", {"sku": "A", "qty": "3", "type": "gift_in"})
    assert await _last_cost(db, stocked) == 50

    priced = await _bare(client, "P", buy_price="30")
    body = {"sku": "P", "qty": "2", "request_id": str(uuid4())}
    first = await _made(client, "/inventory/receive", body)
    # The average has moved by the time of the repeat.
    await _made(client, "/inventory/receive", {"sku": "P", "qty": "2", "unit_cost": "90"})
    assert await _made(client, "/inventory/receive", body) == first
    assert await db.fetchval(
        "SELECT unit_cost FROM tenant_data.stock_transactions WHERE id = $1", UUID(first["id"])) == 30
    assert priced

    await _bare(client, "N")
    got = await client.post(f"{T}/inventory/receive", json={"sku": "N", "qty": "1"})
    assert got.status_code == 422 and "cost" in got.json()["detail"], got.text
    free = await _made(client, "/inventory/receive", {"sku": "N", "qty": "1", "unit_cost": "0"})
    assert await db.fetchval(
        "SELECT unit_cost FROM tenant_data.stock_transactions WHERE id = $1", UUID(free["id"])) == 0
    await _check_sources(db, tenant)


async def test_a_surplus_without_any_cost_is_refused(shop):  # noqa: F811
    client, _, _ = shop
    product = await _bare(client, "N")
    count = await _start(client)
    await _count(client, count["id"], product, "4")
    got = await _approve(client, count["id"], expected=422)
    assert "N" in got["detail"]
