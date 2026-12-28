"""V2: input VAT, other cost and goods that arrive in parts, on the scratch database."""

from __future__ import annotations

import os
from datetime import timedelta
from decimal import Decimal
from uuid import uuid4

import pytest

from core.clock import shop_today
from tests.integration.test_ledger_purchases import _check_sources, _pay, _return
from tests.integration.test_ledger_sales import _journals
from tests.integration.test_pos_e2e import live_settings  # noqa: F401
from tests.integration.test_repeated_requests import _made, _received_po, _supplier
from tests.integration.test_sale_integrity import _product, shop  # noqa: F401

pytestmark = pytest.mark.skipif(
    not (
        os.getenv("INTEGRATION_TEST") == "1"
        and os.getenv("MIGRATE_DATABASE_URL")
        and os.getenv("DATABASE_URL")
    ),
    reason="Set INTEGRATION_TEST=1, MIGRATE_DATABASE_URL and DATABASE_URL to run the purchase VAT checks",
)

T = "/v1/tenant"
D = Decimal


async def _registered(client, on=True):
    saved = await client.patch(f"{T}/settings", json={"vat_registered": on})
    assert saved.status_code == 200, saved.text


async def _order_of(client, supplier, *lines) -> dict:
    """An order that is not received yet. Each line: product, quantity, price."""
    return await _made(client, "/procurement/po", {
        "supplier_id": supplier, "po_no": f"PO-{uuid4().hex[:8]}",
        "lines": [{"product_id": p, "qty": q, "unit_cost": c} for p, q, c in lines]})


async def _receive(client, po, expected=200, **body):
    done = await client.post(f"{T}/procurement/po/{po['id']}/receive", json=body)
    assert done.status_code == expected, done.text


async def _part(client, po, qty, expected=200, **extra):
    await _receive(client, po, expected, lines=[{"line_id": po["lines"][0]["id"], "qty": qty, **extra}])


async def _row(db, po):
    return await db.fetchrow("SELECT * FROM tenant_data.purchase_orders WHERE id = $1", po["id"])


async def _report(client, name, day=None):
    day = day or shop_today()
    params = {"month": day.month, "year": day.year} if name == "mushak-6-10" else {
        "date_from": str(day), "date_to": str(day)}
    got = await client.get(f"{T}/reports/{name}", params=params)
    assert got.status_code == 200, got.text
    return got.json()


async def test_a_registered_shop_claims_the_vat(shop):  # noqa: F811
    client, db, tenant = shop
    await _registered(client)
    a, b = await _product(client), await _product(client, "B")
    po = await _order_of(client, await _supplier(client), (a, "10", "50"), (b, "10", "100"))
    lines = {line["product_id"]: line["id"] for line in po["lines"]}
    expiry = shop_today() + timedelta(days=90)
    await _receive(client, po, supplier_invoice_no="INV-9", other_cost="30", lines=[
        {"line_id": lines[a], "qty": "10", "vat_rate": "15", "batch_no": "B7", "expiry_date": str(expiry)},
        {"line_id": lines[b], "qty": "10", "vat_amount": "50"}])

    assert await _journals(db, tenant, "purchase") == [
        {"1200": D("1530"), "1300": D("125"), "2100": D("-1655")}]
    costs = await db.fetch(
        "SELECT unit_cost, batch_no, expiry_date FROM tenant_data.cost_layers"
        " WHERE tenant_id = $1 AND unit_cost <> 50 ORDER BY unit_cost", tenant)
    assert [tuple(row) for row in costs] == [(D("51"), "B7", expiry), (D("102"), None, None)]
    order = await _row(db, po)
    assert (order["status"], order["total_amount"], order["balance_due"]) == ("received", 1655, 1655)
    await _check_sources(db, tenant)


async def test_a_shop_without_registration_has_the_vat_in_its_cost(shop):  # noqa: F811
    client, db, tenant = shop
    await _registered(client, False)
    po = await _order_of(client, await _supplier(client), (await _product(client), "10", "50"))
    await _part(client, po, "10", vat_rate="15")
    assert await _journals(db, tenant, "purchase") == [{"1200": D("575"), "2100": D("-575")}]
    assert await db.fetchval(
        "SELECT unit_cost FROM tenant_data.cost_layers WHERE tenant_id = $1 AND unit_cost <> 50", tenant) == D("57.5")
    await _check_sources(db, tenant)


async def test_goods_arrive_in_parts_and_the_rest_is_closed(shop):  # noqa: F811
    client, db, tenant = shop
    supplier = await _supplier(client)
    po = await _order_of(client, supplier, (await _product(client), "10", "50"))
    await _part(client, po, "11", expected=400)
    await _part(client, po, "4")
    order = await _row(db, po)
    assert (order["status"], order["received_total"], order["total_amount"]) == ("partially_received", 200, 500)
    await _check_sources(db, tenant)
    bought = (await _report(client, "purchases"))["totals"]
    assert (D(bought["value"]), D(bought["not_received"])) == (200, 300)

    refused = await client.post(f"{T}/procurement/po/{po['id']}/cancel")
    assert refused.status_code == 409, refused.text
    await _pay(client, supplier, "50", po["id"])
    await _part(client, po, "7", expected=400)
    await _part(client, po, "1")
    await _check_sources(db, tenant)

    closed = await client.post(f"{T}/procurement/po/{po['id']}/close")
    assert closed.status_code == 200, closed.text
    order = await _row(db, po)
    assert (order["status"], order["received_total"], order["total_amount"], order["balance_due"]) == (
        "received", None, 250, 200)
    again = await client.post(f"{T}/procurement/po/{po['id']}/close")
    assert again.status_code == 409, again.text
    await _receive(client, po, expected=400)
    await _check_sources(db, tenant)


async def test_the_last_part_completes_the_order(shop):  # noqa: F811
    client, db, tenant = shop
    po = await _order_of(client, await _supplier(client), (await _product(client), "3", "33.33"))
    for _ in range(2):
        await _part(client, po, "1")
    await _receive(client, po)
    order = await _row(db, po)
    assert (order["status"], order["received_total"], order["balance_due"]) == ("received", None, D("99.99"))
    await _check_sources(db, tenant)


async def test_a_repeated_delivery_counts_once(shop):  # noqa: F811
    client, db, tenant = shop
    supplier, product = await _supplier(client), await _product(client)
    po, other = [await _order_of(client, supplier, (product, "10", "50")) for _ in range(2)]
    body = {"request_id": str(uuid4()), "lines": [{"line_id": po["lines"][0]["id"], "qty": "4"}]}
    await _receive(client, po, **body)
    await _receive(client, po, **body)
    assert await db.fetchval("SELECT received_qty FROM tenant_data.po_lines WHERE po_id = $1", po["id"]) == 4
    await _receive(client, other, expected=409, request_id=body["request_id"])
    assert len(await _journals(db, tenant, "purchase")) == 1


async def test_wrong_input_is_refused(shop):  # noqa: F811
    client, db, tenant = shop
    supplier, product = await _supplier(client), await _product(client)
    po, other = [await _order_of(client, supplier, (product, "10", "50")) for _ in range(2)]
    await _receive(client, po, expected=422, supplier_invoice_date=str(shop_today() + timedelta(days=1)))
    await _receive(client, po, expected=400, lines=[{"line_id": other["lines"][0]["id"], "qty": "1"}])
    await _part(client, po, "1.5", expected=422)
    assert await _journals(db, tenant, "purchase") == []


async def test_a_return_gives_back_the_claimed_vat(shop):  # noqa: F811
    client, db, tenant = shop
    await _registered(client)
    product = await _product(client)
    po = await _order_of(client, await _supplier(client), (product, "3", "33.33"))
    await _part(client, po, "3", vat_amount="10")
    for _ in range(3):
        await _return(client, po["id"], product, "1")
        await _check_sources(db, tenant)
    journals = await _journals(db, tenant, "purchase") + await _journals(db, tenant, "purchase_return")
    assert sum(journal.get("1300", D(0)) for journal in journals) == 0
    assert (await _row(db, po))["balance_due"] == 0


async def test_a_return_from_a_part_of_an_order(shop):  # noqa: F811
    client, db, tenant = shop
    product = await _product(client)
    po = await _order_of(client, await _supplier(client), (product, "10", "50"))
    await _part(client, po, "4")
    too_many = await client.post(f"{T}/suppliers/returns", json={
        "po_id": po["id"], "reason": "x", "items": [{"product_id": product, "qty": "5"}]})
    assert too_many.status_code in (400, 409, 422), too_many.text
    await _return(client, po["id"], product, "1")
    assert (await _row(db, po))["received_total"] == 150
    await _check_sources(db, tenant)
    await _receive(client, po)
    await _check_sources(db, tenant)
    assert (await _row(db, po))["total_amount"] == 450


async def test_the_vat_registers_use_the_entered_vat_and_the_invoice_date(shop):  # noqa: F811
    client, db, tenant = shop
    await _registered(client)
    supplier, product = await _supplier(client), await _product(client)
    day = shop_today().replace(day=1) - timedelta(days=1)
    # An order that did not arrive is in no register.
    await _order_of(client, supplier, (product, "10", "50"))
    po = await _order_of(client, supplier, (product, "10", "50"))
    await _receive(client, po, supplier_invoice_no="INV-9", supplier_invoice_date=str(day),
                   lines=[{"line_id": po["lines"][0]["id"], "qty": "10", "vat_rate": "7.5"}])
    register = await _report(client, "mushak-6-1", day)
    assert [(D(r["taxable_value"]), D(r["vat_amount"]), r["vat_entered"]) for r in register["lines"]] == [
        (D("500"), D("37.5"), True)]
    assert (await _report(client, "mushak-6-1"))["lines"] == []

    big = await _order_of(client, supplier, (product, "1000", "300"))
    await _receive(client, big)
    assert [(D(r["taxable_value"]), D(r["vat_amount"]), r["vat_entered"])
            for r in (await _report(client, "mushak-6-10"))["purchases"]] == [(D("300000"), D("0"), False)]

    totals = (await _report(client, "purchases", day))["totals"]
    assert (D(totals["value"]), D(totals["vat"])) == (500, D("37.5"))


async def test_receiving_never_changes_the_sale_price(shop):  # noqa: F811
    client, db, tenant = shop
    saved = await client.patch(f"{T}/settings", json={"default_profit_type": "percent", "default_profit_value": "20"})
    assert saved.status_code == 200, saved.text
    assert (saved.json()["default_profit_type"], D(saved.json()["default_profit_value"])) == ("percent", 20)
    product = await _product(client)
    read = "SELECT sell_price FROM tenant_data.products WHERE id = $1"
    before = await db.fetchval(read, product)
    await _received_po(client, await _supplier(client), product)
    assert await db.fetchval(read, product) == before


async def test_older_orders_are_received_without_a_guessed_vat(shop):  # noqa: F811
    """What the migration does for orders received before it."""
    client, db, tenant = shop
    supplier, product = await _supplier(client), await _product(client)
    po = await _received_po(client, supplier, product)
    receipts = "SELECT * FROM tenant_data.purchase_receipts WHERE po_id = $1"
    path = os.path.join(os.path.dirname(__file__), "../../../../database/migrations/070_purchase_vat.sql")
    async with db.transaction():
        await db.execute("SET LOCAL session_replication_role = replica")
        await db.execute("DELETE FROM tenant_data.purchase_receipt_lines WHERE tenant_id = $1", tenant)
        await db.execute("DELETE FROM tenant_data.purchase_receipts WHERE tenant_id = $1", tenant)
        await db.execute("UPDATE tenant_data.po_lines SET received_qty = 0 WHERE po_id = $1", po)
    with open(path, encoding="utf-8") as file:
        sql = file.read()
    for _ in range(2):
        await db.execute(sql)
    row = await db.fetchrow(receipts, po)
    assert (row["vat_entered"], row["other_cost"], row["supplier_invoice_date"]) == (False, 0, shop_today())
    line = await db.fetchrow("SELECT * FROM tenant_data.purchase_receipt_lines WHERE receipt_id = $1", row["id"])
    assert (line["qty"], line["goods_value"], line["vat_amount"]) == (10, 500, 0)
    assert await db.fetchval("SELECT received_qty FROM tenant_data.po_lines WHERE po_id = $1", po) == 10
    await _return(client, po, product, "10")
    await _check_sources(db, tenant)
