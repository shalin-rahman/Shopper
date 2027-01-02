"""IMEI and serial numbers follow each piece from purchase to sale and back (D55)."""

from __future__ import annotations

import asyncio
import os
from uuid import uuid4

import pytest

from tests.integration.test_mushak_621 import T
from tests.integration.test_pos_e2e import live_settings  # noqa: F401
from tests.integration.test_repeated_requests import _made, _supplier
from tests.integration.test_sale_integrity import _order, _product, _sell, shop  # noqa: F401

pytestmark = pytest.mark.skipif(
    not (
        os.getenv("INTEGRATION_TEST") == "1"
        and os.getenv("MIGRATE_DATABASE_URL")
        and os.getenv("DATABASE_URL")
    ),
    reason="Set INTEGRATION_TEST=1, MIGRATE_DATABASE_URL and DATABASE_URL to run the serial number checks",
)


async def _phone(client, sku="PHONE", months=12) -> str:
    """A marked product with no stock."""
    return (await _made(client, "/products", {
        "sku": sku, "name_en": sku, "name_bn": sku, "buy_price": "50", "sell_price": "89.90",
        "has_serials": True, "warranty_months": months}))["id"]


async def _receive(client, numbers, qty=None, sku="PHONE", expected=201):
    got = await client.post(f"{T}/inventory/receive", json={
        "sku": sku, "qty": str(qty or len(numbers)), "unit_cost": "50", "paid_by": "cash", "serials": numbers})
    assert got.status_code == expected, got.text
    return got.json()


def _lines(product, numbers, qty=None) -> list:
    return [{"product_id": product, "description": "Phone", "qty": str(qty or len(numbers)),
             "unit_price": "89.90", "serials": numbers}]


async def _draft(client, product, numbers, qty=None) -> str:
    return (await _made(client, "/invoices", {"lines": _lines(product, numbers, qty)}))["id"]


async def _bill(client, product, numbers) -> str:
    invoice = await _draft(client, product, numbers)
    issued = await client.post(f"{T}/invoices/{invoice}/issue")
    assert issued.status_code == 200, issued.text
    return invoice


async def _status(db, tenant) -> dict:
    return {r["serial_no"]: r["status"] for r in await db.fetch(
        "SELECT serial_no, status FROM tenant_data.serial_numbers WHERE tenant_id = $1", tenant)}


async def _stock(db, product):
    return await db.fetchval(
        "SELECT SUM(quantity) FROM tenant_data.stock_levels WHERE product_id = $1::uuid", product)


async def _get(client, path, expected=200):
    got = await client.get(f"{T}{path}")
    assert got.status_code == expected, got.text
    return got.json()


async def _kinds(client, number) -> list[str]:
    found = (await _get(client, f"/serials?q={number}"))["items"]
    return [e["kind"] for e in (await _get(client, f"/serials/{found[0]['id']}"))["events"]]


async def _refused(client, method, path, body, status, text):
    got = await client.request(method, f"{T}{path}", json=body)
    assert got.status_code == status and text in got.text, got.text


async def _branch(client) -> str:
    return (await _made(client, "/branches", {"name": "Two", "code": "TWO"}))["id"]


async def test_bought_sold_and_found_with_its_history(shop):  # noqa: F811
    client, db, tenant = shop
    product, supplier = await _phone(client), await _supplier(client)
    po = await _made(client, "/procurement/po", {
        "supplier_id": supplier, "po_no": "PO-1", "lines": [{"product_id": product, "qty": "2", "unit_cost": "50"}]})
    line = await db.fetchval("SELECT id FROM tenant_data.po_lines WHERE po_id = $1::uuid", po["id"])
    got = await client.post(f"{T}/procurement/po/{po['id']}/receive", json={
        "lines": [{"line_id": str(line), "qty": "2", "serials": ["imei 1", "IMEI2"]}]})
    assert got.status_code in (200, 201), got.text
    assert await _status(db, tenant) == {"IMEI1": "in_stock", "IMEI2": "in_stock"}

    invoice = await _bill(client, product, ["imei1"])
    assert await _status(db, tenant) == {"IMEI1": "sold", "IMEI2": "in_stock"}
    assert await _stock(db, product) == 1

    found = (await _get(client, "/serials?q=mei1"))["items"]
    assert [f["serial_no"] for f in found] == ["IMEI1"] and found[0]["invoice_id"] == invoice
    history = await _get(client, f"/serials/{found[0]['id']}")
    assert history["warranty_until"] and [e["kind"] for e in history["events"]] == ["received", "sold"]
    assert history["events"][0]["supplier_name"] and history["events"][0]["po_no"] == "PO-1"
    assert history["events"][1]["invoice_id"] == invoice
    choose = (await _get(client, f"/serials?product_id={product}&in_stock=true"))["items"]
    assert [c["serial_no"] for c in choose] == ["IMEI2"]
    receipt = await client.get(f"{T}/receipts/{invoice}")
    assert "S/N: IMEI1" in receipt.text
    assert (await _get(client, f"/invoices/{invoice}"))["lines"][0]["serials"] == ["IMEI1"]

    # Sent back to the supplier.
    back = {"po_id": po["id"], "reason": "x", "items": [{"product_id": product, "qty": "1"}]}
    await _refused(client, "POST", "/suppliers/returns", back, 409, "Give the serial numbers")
    back["items"][0]["serials"] = ["IMEI2"]
    await _made(client, "/suppliers/returns", back)
    assert (await _status(db, tenant))["IMEI2"] == "gone"


async def test_a_sale_in_the_shop_names_each_piece_and_a_number_sells_once(shop):  # noqa: F811
    client, db, tenant = shop
    product = await _phone(client)
    await _receive(client, ["A1", "A2", "A3"])
    draft = await _draft(client, product, [], qty=2)
    await _refused(client, "POST", f"/invoices/{draft}/issue", None, 400, "one serial number for each piece")
    line = (await _get(client, f"/invoices/{draft}"))["lines"][0]["id"]
    await _refused(client, "POST", f"/invoices/{draft}/issue", {"serials": {line: ["A1"]}}, 400, "each piece")
    issued = await client.post(f"{T}/invoices/{draft}/issue", json={"serials": {line: ["A1", "A2"]}})
    assert issued.status_code == 200, issued.text

    first, second = await _draft(client, product, ["A3"]), await _draft(client, product, ["A3"])
    answers = await asyncio.gather(*(client.post(f"{T}/invoices/{i}/issue") for i in (first, second)))
    assert sorted(a.status_code for a in answers) == [200, 409], [a.text for a in answers]
    assert await _stock(db, product) == 0
    assert set((await _status(db, tenant)).values()) == {"sold"}


async def test_return_cancel_and_correction_free_the_numbers(shop):  # noqa: F811
    client, db, tenant = shop
    product = await _phone(client)
    await _receive(client, ["A1", "A2", "A3"])
    invoice = await _bill(client, product, ["A1", "A2"])
    back = {"invoice_id": invoice, "reason": "x", "items": [{"product_id": product, "qty": "1"}]}
    await _refused(client, "POST", "/invoices/returns", back, 400, "Choose the serial numbers")
    back["items"][0]["serials"] = ["A3"]
    await _refused(client, "POST", "/invoices/returns", back, 400, "was not sold on this line")
    back["items"][0]["serials"] = ["A2"]
    await _made(client, "/invoices/returns", back)
    assert await _status(db, tenant) == {"A1": "sold", "A2": "in_stock", "A3": "in_stock"}

    other = await _bill(client, product, ["A2"])
    fixed = await client.post(f"{T}/invoices/{other}/replace", json={
        "reason": "wrong phone", "request_id": str(uuid4()), "lines": _lines(product, ["A3"])})
    assert fixed.status_code == 201, fixed.text
    assert await _status(db, tenant) == {"A1": "sold", "A2": "in_stock", "A3": "sold"}
    gone = await client.post(f"{T}/invoices/{fixed.json()['id']}/cancel", json={"reason": "x"})
    assert gone.status_code == 200, gone.text
    assert await _status(db, tenant) == {"A1": "sold", "A2": "in_stock", "A3": "in_stock"}
    assert await _kinds(client, "A3") == ["received", "sold", "sale_cancelled"]
    assert await _stock(db, product) == 2


async def test_a_correction_keeps_the_old_numbers(shop):  # noqa: F811
    client, db, tenant = shop
    product = await _phone(client)
    await _receive(client, ["A1", "A2", "A3"])
    invoice = await _bill(client, product, ["A1", "A2"])
    # The same numbers, then one old and one new, then none given.
    for numbers, qty, sold, missing in (
        (["A1", "A2"], 2, {"A1", "A2"}, 0), (["A1", "A3"], 2, {"A1", "A3"}, 0), ([], 2, set(), 2),
    ):
        fixed = await client.post(f"{T}/invoices/{invoice}/replace", json={
            "reason": "wrong price", "request_id": str(uuid4()), "lines": _lines(product, numbers, qty)})
        assert fixed.status_code == 201, fixed.text
        invoice = fixed.json()["id"]
        line = (await _get(client, f"/invoices/{invoice}"))["lines"][0]
        assert (set(line["serials"] or []), line["serials_missing"]) == (sold, missing)
        assert {n for n, s in (await _status(db, tenant)).items() if s == "sold"} == sold
        assert await _stock(db, product) == 1


async def test_moved_written_off_and_put_right(shop):  # noqa: F811
    client, db, tenant = shop
    product = await _phone(client)
    received = await _receive(client, ["A1", "A2", "A3"])
    await _receive(client, ["A1"], expected=409)
    two = await _branch(client)
    move = {"sku": "PHONE", "qty": "1", "to_branch_id": two}
    await _refused(client, "POST", "/inventory/transfer", move, 409, "Give the serial numbers")
    await _made(client, "/inventory/transfer", {**move, "serials": ["A1"]})
    assert await _kinds(client, "A1") == ["received", "moved_out", "moved_in"]
    draft = await _draft(client, product, ["A1"])
    await _refused(client, "POST", f"/invoices/{draft}/issue", None, 409, "at another branch")

    off = {"sku": "PHONE", "qty": "1", "type": "damage"}
    await _refused(client, "POST", "/inventory/adjust", off, 409, "Give the serial numbers")
    await _refused(client, "POST", "/inventory/adjust", {**off, "serials": ["A9"]}, 409, "A9 is not in stock")
    await _made(client, "/inventory/adjust", {**off, "serials": ["A2"]})
    assert await _status(db, tenant) == {"A1": "in_stock", "A2": "gone", "A3": "in_stock"}

    change = await db.fetchval(
        "SELECT id FROM tenant_data.stock_transactions WHERE product_id = $1::uuid AND transaction_type = 'damage'",
        product)
    if change is None:
        change = await db.fetchval(
            "SELECT stock_transaction_id FROM tenant_data.serial_events WHERE kind = 'written_off' AND tenant_id = $1",
            tenant)
    fixed = await client.patch(f"{T}/inventory/changes/{change}", json={
        "reason": "the other one", "request_id": str(uuid4()), "serials": ["A3"]})
    assert fixed.status_code == 201, fixed.text
    assert await _status(db, tenant) == {"A1": "in_stock", "A2": "in_stock", "A3": "gone"}
    assert received


async def test_a_till_sale_without_numbers_is_listed_until_filled_in(shop):  # noqa: F811
    client, db, tenant = shop
    product = await _phone(client)
    await _receive(client, ["A1", "A2", "A3"])
    sale = await _sell(client, db, _order(product, 2))
    missing = (await _get(client, "/serials/missing"))["items"]
    assert [(m["invoice_id"], m["missing"]) for m in missing] == [(str(sale["id"]), 2)]
    path = f"/serials/lines/{missing[0]['line_id']}"
    await _refused(client, "POST", path, {"serials": ["A1", "A2", "A3"]}, 409, "more serial numbers")
    for left, number in ((1, "a1"), (0, "A2")):
        filled = await client.post(f"{T}{path}", json={"serials": [number]})
        assert filled.status_code == 204, filled.text
        assert sum(m["missing"] for m in (await _get(client, "/serials/missing"))["items"]) == left
    assert (await _get(client, f"/invoices/{sale['id']}"))["lines"][0]["serials"] == ["A1", "A2"]
    assert await _status(db, tenant) == {"A1": "sold", "A2": "sold", "A3": "in_stock"}

    # A till that sends a number already sold: the sale is kept, the number is not.
    order = _order(product)
    order["items"][0]["serials"] = ["A1"]
    await _sell(client, db, order)
    assert [m["missing"] for m in (await _get(client, "/serials/missing"))["items"]] == [1]
    assert (await _kinds(client, "A1"))[-1] == "refused"


async def test_numbers_for_stock_already_there(shop):  # noqa: F811
    client, db, tenant = shop
    product = await _product(client)  # 1000 pieces, not marked
    await _refused(client, "POST", "/serials/register", {"product_id": product, "serials": ["B1"]}, 400, "not marked")
    assert (await client.patch(f"{T}/products/{product}", json={"has_serials": True})).status_code == 200
    assert [u["missing"] for u in (await _get(client, "/serials/unnumbered"))["items"]] == [1000]
    added = await _made(client, "/serials/register", {"product_id": product, "serials": ["B1", "B2"]})
    assert [i["serial_no"] for i in added["items"]] == ["B1", "B2"]
    assert [u["missing"] for u in (await _get(client, "/serials/unnumbered"))["items"]] == [998]
    phone = await _phone(client)
    await _refused(client, "POST", "/serials/register", {"product_id": phone, "serials": ["C1"]}, 409, "than pieces")

    one, two = (i["id"] for i in added["items"])
    await _refused(client, "PATCH", f"/serials/{one}", {"serial_no": "b2"}, 409, "already used")
    invoice = await _bill(client, product, ["B1"])
    assert (await client.patch(f"{T}/serials/{one}", json={"serial_no": "B7"})).status_code == 204
    assert (await _get(client, f"/invoices/{invoice}"))["lines"][0]["serials"] == ["B7"]
    await _refused(client, "POST", f"/serials/{one}/take-off", None, 409, "not in stock")
    assert (await client.post(f"{T}/serials/{two}/take-off")).status_code == 204
    assert await _status(db, tenant) == {"B7": "sold", "B2": "gone"}
    assert await _stock(db, product) == 999
    await _get(client, f"/serials/{uuid4()}", expected=404)


async def test_a_product_that_is_not_marked_sells_as_before(shop):  # noqa: F811
    client, db, _ = shop
    product = await _product(client)
    await _refused(client, "POST", "/inventory/receive", {
        "sku": "A", "qty": "1", "unit_cost": "50", "paid_by": "cash", "serials": ["X"]}, 400, "not marked")
    invoice = await _bill(client, product, [""])
    assert (await _get(client, f"/invoices/{invoice}"))["lines"][0]["serials"] in (None, [])
    assert (await _get(client, "/serials/missing"))["items"] == []


async def test_a_receipt_stays_while_a_piece_is_at_another_branch(shop):  # noqa: F811
    client, db, tenant = shop
    product = await _phone(client)
    await _receive(client, ["A1", "A2"])
    receipt = await db.fetchval(
        "SELECT stock_transaction_id FROM tenant_data.serial_events WHERE kind = 'received' AND tenant_id = $1 LIMIT 1",
        tenant)
    two = await _branch(client)
    await _made(client, "/inventory/transfer", {"sku": "PHONE", "qty": "1", "to_branch_id": two, "serials": ["A1"]})
    await _receive(client, ["A3", "A4"])
    await _refused(client, "PATCH", f"/inventory/changes/{receipt}", {
        "reason": "typing error", "request_id": str(uuid4()), "serials": ["A2", "A5"]}, 409,
        "A1 has moved to another branch")
    assert await _stock(db, product) == 4


async def test_a_short_count_asks_for_the_missing_numbers_first(shop):  # noqa: F811
    client, db, tenant = shop
    product = await _phone(client)
    await _receive(client, ["A1", "A2"])

    async def count() -> str:
        made = (await _made(client, "/inventory/counts", {}))["id"]
        saved = await client.put(f"{T}/inventory/counts/{made}/lines", json={
            "lines": [{"product_id": product, "counted_qty": "1"}]})
        assert saved.status_code == 200, saved.text
        return f"/inventory/counts/{made}"

    first = await count()
    await _refused(client, "POST", f"{first}/approve", {}, 409, "PHONE: cancel this count")
    assert (await client.post(f"{T}{first}/cancel", json={})).status_code == 200
    await _made(client, "/inventory/adjust", {"sku": "PHONE", "qty": "1", "type": "damage", "serials": ["A2"]})
    second = await client.post(f"{T}{await count()}/approve", json={})
    assert second.status_code == 200, second.text
    assert await _status(db, tenant) == {"A1": "in_stock", "A2": "gone"}


async def test_the_warranty_starts_when_the_bill_is_issued(shop):  # noqa: F811
    client, db, _tenant = shop
    product = await _phone(client)
    await _receive(client, ["A1"])
    draft = await _draft(client, product, ["A1"])
    await db.execute(
        "UPDATE tenant_data.invoices SET created_at = created_at - interval '40 days' WHERE id = $1::uuid", draft)
    issued = await client.post(f"{T}/invoices/{draft}/issue")
    assert issued.status_code == 200, issued.text
    found = (await _get(client, "/serials?q=A1"))["items"][0]
    assert found["sold_at"][:10] == str(await db.fetchval("SELECT (now() AT TIME ZONE 'UTC')::date"))
