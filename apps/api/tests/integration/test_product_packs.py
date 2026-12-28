"""Buy by box, sell by piece (U2), on the scratch database."""

from __future__ import annotations

import os
from decimal import Decimal
from uuid import UUID, uuid4

import pytest

from scripts.check_books import check_shop
from tests.integration.test_ledger_sales import _balance, _journals
from tests.integration.test_pos_e2e import live_settings  # noqa: F401
from tests.integration.test_repeated_requests import _made, _supplier
from tests.integration.test_sale_integrity import shop  # noqa: F401

pytestmark = pytest.mark.skipif(
    not (
        os.getenv("INTEGRATION_TEST") == "1"
        and os.getenv("MIGRATE_DATABASE_URL")
        and os.getenv("DATABASE_URL")
    ),
    reason="Set INTEGRATION_TEST=1, MIGRATE_DATABASE_URL and DATABASE_URL to run the pack checks",
)

T = "/v1/tenant"
D = Decimal


async def _soap(client, sku="SOAP", **extra) -> str:
    return (await _made(client, "/products", {
        "sku": sku, "name_en": sku, "name_bn": sku, "sell_price": "6", "vat_rate_pct": "0", **extra}))["id"]


async def _box(client, product, factor=24, **extra) -> str:
    return (await _made(client, f"/products/{product}/packs", {"name_en": "box", "factor": factor, **extra}))["id"]


async def _bought(client, supplier, *lines) -> dict:
    po = await _made(client, "/procurement/po", {
        "supplier_id": supplier, "po_no": f"PO-{uuid4().hex[:8]}", "lines": list(lines)})
    await _made(client, f"/procurement/po/{po['id']}/receive", {})
    return po


async def _sold(client, *lines) -> dict:
    invoice = await _made(client, "/invoices", {"invoice_no": uuid4().hex[:12], "lines": [
        {"description": "Soap", **line} for line in lines]})
    return await _made(client, f"/invoices/{invoice['id']}/issue", {})


async def _held(client, product) -> D:
    return D((await client.get(f"{T}/products/{product}")).json()["stock_quantity"])


async def _refused(client, method, path, body, status, part=""):
    got = await client.request(method, f"{T}{path}", json=body)
    assert got.status_code == status and part in got.text, f"{got.status_code} {got.text}"


async def test_buy_two_boxes_sell_one_and_five_pieces(shop):  # noqa: F811
    client, db, tenant = shop
    soap, supplier = await _soap(client), await _supplier(client)
    box = await _box(client, soap, sell_price="130")

    po = await _bought(client, supplier, {"product_id": soap, "pack_id": box, "pack_qty": 2, "pack_cost": "100"})
    [line] = po["lines"]
    assert [D(line[k]) for k in ("qty", "unit_cost", "line_total", "pack_qty", "pack_factor")] == [
        48, D("4.1667"), 200, 2, 24]
    assert D(po["total_amount"]) == 200 and await _held(client, soap) == 48
    # 48 pieces at 4.1667 are worth 200.0016; the shop owes 200.
    assert await _journals(db, tenant, "purchase") == [{"1200": D("200.0016"), "2100": D(-200), "5002": D("-0.0016")}]
    assert await check_shop(db, tenant, D(0)) == []

    sale = await _sold(
        client, {"product_id": soap, "pack_id": box, "pack_qty": 1, "pack_price": "130"},
        {"product_id": soap, "qty": 5, "unit_price": "6"})
    assert D(sale["total_amount"]) == 160 and await _held(client, soap) == 19
    assert await _balance(db, tenant, "5000") == D("4.1667") * 29
    assert await check_shop(db, tenant) == []

    by_pack = next(line for line in sale["lines"] if line["pack_id"])
    assert (D(by_pack["qty"]), D(by_pack["unit_price"]), D(by_pack["line_total"])) == (24, D("5.4167"), 130)

    # Papers show the box and its own price.
    for lang in ("en", "bn"):
        receipt = await client.get(f"{T}/receipts/{sale['id']}?lang={lang}")
        [text] = [row for row in receipt.text.splitlines() if "1 box (24 pcs)" in row]
        assert text.split()[-2:] == ["130.00", "130.00"] and len(text) <= 42
        assert (await client.get(f"{T}/receipts/{sale['id']}/pdf?lang={lang}")).status_code == 200
    assert (await client.get(f"{T}/invoices/{sale['id']}/mushak")).status_code == 200

    # 3 pieces from the box line cost what they cost in the box: 3 x 130 / 24.
    back = await _made(client, "/invoices/returns", {"invoice_id": sale["id"], "reason": "x", "items": [
        {"product_id": soap, "qty": 3, "invoice_line_id": by_pack["id"]}]})
    assert D(back["total_adjustment"]) == D("16.25") and await _held(client, soap) == 22
    # Without a line, the loose pieces go back first.
    back = await _made(client, "/invoices/returns", {"invoice_id": sale["id"], "reason": "x", "items": [
        {"product_id": soap, "qty": 3}]})
    assert D(back["total_adjustment"]) == 18
    await _refused(client, "POST", "/invoices/returns", {"invoice_id": sale["id"], "reason": "x", "items": [
        {"product_id": soap, "qty": 22, "invoice_line_id": by_pack["id"]}]}, 400, "exceeds")
    await _made(client, "/invoices/returns", {"invoice_id": sale["id"], "reason": "x", "items": [
        {"product_id": soap, "qty": 23}]})
    assert await db.fetchval("SELECT total_amount FROM tenant_data.invoices WHERE id = $1", UUID(sale["id"])) == 0
    assert await _held(client, soap) == 48
    assert await check_shop(db, tenant) == []


async def test_boxes_go_back_to_the_supplier_in_pieces_until_nothing_is_owed(shop):  # noqa: F811
    client, db, tenant = shop
    soap, supplier = await _soap(client), await _supplier(client)
    box = await _box(client, soap, 3)
    po = await _bought(client, supplier, {"product_id": soap, "pack_id": box, "pack_qty": 1, "pack_cost": "100"})
    for left in ("66.67", "33.34", "0"):
        await _made(client, "/suppliers/returns", {
            "po_id": po["id"], "reason": "x", "items": [{"product_id": soap, "qty": 1}]})
        row = await db.fetchrow(
            "SELECT total_amount, balance_due FROM tenant_data.purchase_orders WHERE id = $1", UUID(po["id"]))
        assert set(row) == {D(left)}
        assert await check_shop(db, tenant) == []


async def test_a_weighed_order_can_be_paid_in_full(shop):  # noqa: F811
    client, db, tenant = shop
    rice, supplier = await _soap(client, "RICE", unit="kg"), await _supplier(client)
    po = await _bought(client, supplier, {"product_id": rice, "qty": "1.255", "unit_cost": "99.99"})
    assert D(po["total_amount"]) == D("125.49")
    await _made(client, "/procurement/payments", {
        "supplier_id": supplier, "po_id": po["id"], "payment_no": "SP", "amount": "125.49", "payment_method": "cash"})
    assert await db.fetchval(
        "SELECT balance_due FROM tenant_data.purchase_orders WHERE id = $1", UUID(po["id"])) == 0
    assert await check_shop(db, tenant) == []
    await _refused(client, "POST", "/procurement/po", {"supplier_id": supplier, "po_no": "X", "lines": [
        {"product_id": rice, "qty": 100, "unit_cost": "1.23456"}]}, 422)


@pytest.mark.parametrize("paid_by, account, posted", [
    ("cash", "1000", {"1200": D("100.0008"), "1000": D(-100), "5002": D("-0.0008")}),
    ("supplier_credit", "2100", {"1200": D("100.0008"), "2100": D(-100), "5002": D("-0.0008")}),
    ("owner", "3000", {"1200": D("100.0008"), "3000": D("-100.0008")}),
])
async def test_boxes_received_without_an_order(shop, paid_by, account, posted):  # noqa: F811
    client, db, tenant = shop
    soap, supplier = await _soap(client), await _supplier(client)
    box = await _box(client, soap)
    body = {"sku": "SOAP", "pack_id": box, "pack_qty": 1, "pack_cost": "100", "paid_by": paid_by,
            "supplier_id": supplier, "request_id": str(uuid4())}
    first = await _made(client, "/inventory/receive", body)
    # Sent again, it counts once, also when the pack was switched off since. Another cost is another delivery.
    await client.patch(f"{T}/products/{soap}/packs/{box}", json={"is_active": False})
    assert await _made(client, "/inventory/receive", body) == first
    await _refused(client, "POST", "/inventory/receive", {**body, "pack_cost": "101"}, 409)
    await _refused(client, "POST", "/inventory/receive", {**body, "request_id": str(uuid4())}, 422, "switched off")
    assert await _held(client, soap) == 24
    kind = "purchase" if paid_by == "supplier_credit" else "stock_in"
    assert await _journals(db, tenant, kind) == [posted]
    assert await check_shop(db, tenant, D(0)) == []


async def test_a_used_pack_keeps_its_name_and_size(shop):  # noqa: F811
    client, _db, _tenant = shop
    soap, supplier = await _soap(client), await _supplier(client)
    box = await _box(client, soap, 12)
    path = f"/products/{soap}/packs/{box}"
    changed = await client.patch(f"{T}{path}", json={"factor": 24, "name_bn": "বাক্স"})
    assert changed.status_code == 200 and D(changed.json()["factor"]) == 24

    await _bought(client, supplier, {"product_id": soap, "pack_id": box, "pack_qty": 1, "pack_cost": "100"})
    for change in ({"factor": 12}, {"name_en": "carton"}, {"name_bn": "কার্টন"}):
        await _refused(client, "PATCH", path, change, 409, "make a new one")
    # The price, the barcode and the same values again are fine.
    same = await client.patch(f"{T}{path}", json={"factor": "24", "name_en": "box", "sell_price": "140", "barcode": "BOX-1"})
    assert same.status_code == 200, same.text

    # Switched off, it leaves its name and barcode to a new pack, and cannot come back beside it.
    assert (await client.patch(f"{T}{path}", json={"is_active": False})).status_code == 200
    await _box(client, soap, 12, barcode="BOX-1")
    await _refused(client, "PATCH", path, {"is_active": True}, 409)
    await _refused(client, "POST", "/procurement/po", {"supplier_id": supplier, "po_no": "X", "lines": [
        {"product_id": soap, "pack_id": box, "pack_qty": 1, "pack_cost": "100"}]}, 422, "switched off")
    packs = (await client.get(f"{T}/products/{soap}/packs")).json()
    assert [(D(p["factor"]), p["is_active"]) for p in packs] == [(12, True), (24, False)]


async def test_names_barcodes_and_sizes_that_are_refused(shop):  # noqa: F811
    client, _db, _tenant = shop
    soap = await _soap(client, barcode="SOAP-1")
    rice = await _soap(client, "RICE", unit="kg")
    box = await _box(client, soap, barcode="BOX-1")
    packs = f"/products/{soap}/packs"
    await _refused(client, "POST", packs, {"name_en": "BOX", "factor": 6}, 409, "this name")
    await _refused(client, "POST", packs, {"name_en": "half", "factor": "12.5"}, 422, "whole number")
    await _refused(client, "POST", packs, {"name_en": "one", "factor": 1}, 422)
    assert D((await _made(client, f"/products/{rice}/packs", {"name_en": "sack", "factor": "12.5"}))["factor"]) == D("12.5")
    # One barcode is one thing in the shop.
    for code in ("SOAP-1", "BOX-1"):
        await _refused(client, "POST", f"/products/{rice}/packs", {"name_en": "x", "factor": 6, "barcode": code}, 409)
    await _refused(client, "PATCH", f"/products/{rice}", {"barcode": "BOX-1"}, 409, "box of SOAP")
    await _refused(client, "POST", "/products", {
        "sku": "N", "name_en": "N", "name_bn": "N", "barcode": "BOX-1"}, 409)
    # The barcode made from a SKU too.
    await _made(client, packs, {"name_en": "carton", "factor": 6, "barcode": "CARTON6"})
    await _refused(client, "POST", "/products", {"sku": "CARTON-6", "name_en": "N", "name_bn": "N"}, 409)
    # A pack of another product.
    await _refused(client, "POST", "/invoices", {"invoice_no": "I", "lines": [
        {"product_id": rice, "description": "x", "pack_id": box, "pack_qty": 1, "pack_price": 1}]}, 422, "no such pack")
    await _refused(client, "PATCH", f"/products/{rice}/packs/{box}", {"sell_price": 1}, 404)


async def test_the_till_sells_a_box(shop):  # noqa: F811
    client, db, tenant = shop
    soap, rice = await _soap(client, stock_quantity=100, buy_price="4"), await _soap(client, "RICE", unit="kg")
    box = await _box(client, soap, sell_price="100", barcode="BOX-1")
    await _box(client, rice, 50)
    products = {p["sku"]: p for p in (await client.get(f"{T}/pos/sync")).json()["products"]}
    [pack] = products["SOAP"]["packs"]
    assert (pack["id"], D(str(pack["factor"])), D(str(pack["sell_price"])), pack["barcode"]) == (box, 24, 100, "BOX-1")
    assert products["RICE"]["packs"][0]["sell_price"] is None

    def order(product, quantity="48"):
        return {"id": str(uuid4()), "orderNumber": uuid4().hex[:12], "subtotal": "200", "total": "200", "items": [{
            "productId": product, "productName": "Soap", "quantity": quantity, "unitPrice": "4.17", "vatRatePct": 0,
            "packId": box, "packQty": 2, "packPrice": "100.00"}]}

    # The factor the till knew counts: the pack may have changed while it was offline.
    old, good, wrong = order(soap, "24"), order(soap), order(rice)
    punch = (await client.post(f"{T}/pos/offline-punch", json=[old, good, wrong])).json()
    assert punch["synced_local_ids"] == [old["id"], good["id"]], punch
    assert punch["rejected"][0]["local_id"] == wrong["id"]
    lines = await db.fetch(
        "SELECT qty, unit_price, line_total, pack_qty, pack_factor FROM tenant_data.invoice_lines"
        " WHERE tenant_id = $1 ORDER BY pack_factor", tenant)
    assert [tuple(line) for line in lines] == [(24, D("8.3333"), 200, 2, 12), (48, D("4.1667"), 200, 2, 24)]
    assert await _held(client, soap) == 28
    assert await check_shop(db, tenant) == []
