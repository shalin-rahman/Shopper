"""Purchases, stock changes, expenses and transfers post one balanced journal each, on the scratch database."""

from __future__ import annotations

import os
from datetime import timedelta
from decimal import Decimal
from uuid import UUID, uuid4

import pytest

from core.clock import shop_today
from tests.integration.test_invoice_money import INVOICES
from tests.integration.test_ledger_sales import _balance, _check_books, _count, _issued, _journals
from tests.integration.test_pos_e2e import live_settings  # noqa: F401
from tests.integration.test_repeated_requests import _category, _made, _received_po, _refused, _supplier
from tests.integration.test_sale_integrity import _order, _product, _sell, shop  # noqa: F401

pytestmark = pytest.mark.skipif(
    not (
        os.getenv("INTEGRATION_TEST") == "1"
        and os.getenv("MIGRATE_DATABASE_URL")
        and os.getenv("DATABASE_URL")
    ),
    reason="Set INTEGRATION_TEST=1, MIGRATE_DATABASE_URL and DATABASE_URL to run the ledger checks",
)

T = "/v1/tenant"
D = Decimal


async def _check_sources(db, tenant):
    """Stock and payables in the books equal the goods and the orders they stand for."""
    await _check_books(db, tenant)
    layers = await db.fetchval(
        "SELECT COALESCE(SUM(quantity_remaining * unit_cost), 0) FROM tenant_data.cost_layers WHERE tenant_id = $1",
        tenant)
    # A movement's cost is kept to 4 decimals, so allow half of the last one for each unit moved out.
    out = await db.fetchval(
        "SELECT COALESCE(SUM(quantity), 0) FROM tenant_data.stock_transactions"
        " WHERE tenant_id = $1 AND transaction_type = 'out'", tenant)
    assert abs(await _balance(db, tenant, "1200") - layers) <= D("0.00005") * out + D("0.0001")
    owed = await db.fetchval(
        """
        SELECT (SELECT COALESCE(SUM(COALESCE(received_total, total_amount)), 0)
                FROM tenant_data.purchase_orders
                WHERE tenant_id = $1 AND status IN ('received', 'partially_received'))
             - (SELECT COALESCE(SUM(amount), 0) FROM tenant_data.supplier_payments
                WHERE tenant_id = $1 AND voided_at IS NULL)
        """, tenant)
    assert await _balance(db, tenant, "2100") == -owed


async def _pay(client, supplier, amount, po=None, expected=201, **extra):
    paid = await client.post(f"{T}/procurement/payments", json={
        "supplier_id": supplier, "po_id": po, "payment_no": f"SP-{uuid4().hex[:8]}", "amount": amount,
        "payment_method": "cash", **extra})
    assert paid.status_code == expected, paid.text
    return paid.json()


async def _return(client, po, product, qty):
    return await _made(client, "/suppliers/returns", {
        "po_id": po, "reason": "x", "items": [{"product_id": product, "qty": qty}]})


async def test_opening_stock_and_the_product_form(shop):  # noqa: F811
    client, db, tenant = shop
    product = await _product(client)
    assert await _journals(db, tenant, "stock_opening") == [{"1200": D("50000"), "3000": D("-50000")}]
    line = await db.fetchrow(
        "SELECT l.*, b.is_main FROM tenant_data.ledger_entries l JOIN tenant_data.branches b ON b.id = l.branch_id"
        " WHERE l.tenant_id = $1 LIMIT 1", tenant)
    assert line["entry_date"] == shop_today() and line["is_main"] and line["created_by"]

    for total in ("1010", "1006"):
        done = await client.patch(f"{T}/products/{product}", json={"stock_quantity": total})
        assert done.status_code == 200, done.text
    assert await _journals(db, tenant, "stock_opening") == [
        {"1200": D("50000"), "3000": D("-50000")}, {"1200": D("500"), "3000": D("-500")}]
    assert await _journals(db, tenant, "stock_out") == [{"5002": D("200"), "1200": D("-200")}]
    await _check_sources(db, tenant)


async def test_a_received_order_and_its_payment(shop):  # noqa: F811
    client, db, tenant = shop
    product, supplier = await _product(client), await _supplier(client)
    po = await _received_po(client, supplier, product)
    assert await _journals(db, tenant, "purchase") == [{"1200": D("500"), "2100": D("-500")}]
    again = await client.post(f"{T}/procurement/po/{po}/receive", json={})
    assert again.status_code == 400

    await _pay(client, supplier, "200", po)
    assert await _journals(db, tenant, "supplier_payment") == [{"2100": D("200"), "1000": D("-200")}]
    assert await _balance(db, tenant, "2100") == -300
    await _check_sources(db, tenant)


@pytest.mark.parametrize("method, code", [
    ("cash", "1000"), ("bank", "1001"), ("check", "1001"), ("bkash", "1002"), ("nagad", "1002"), ("rocket", "1002")])
async def test_a_supplier_is_paid_from_the_right_account(shop, method, code):  # noqa: F811
    client, db, tenant = shop
    supplier = await _supplier(client)
    po = await _received_po(client, supplier, await _product(client))
    await _pay(client, supplier, "100", po, payment_method=method)
    assert await _journals(db, tenant, "supplier_payment") == [{"2100": D("100"), code: D("-100")}]


@pytest.mark.parametrize("po_cost, difference", [("50", None), ("40", D("10")), ("60", D("-10"))])
async def test_a_return_to_the_supplier(shop, po_cost, difference):  # noqa: F811
    """The oldest goods leave, at 50 each. What the supplier credits is the price of the order."""
    client, db, tenant = shop
    product, supplier = await _product(client), await _supplier(client)
    po = await _made(client, "/procurement/po", {
        "supplier_id": supplier, "po_no": "P1", "lines": [{"product_id": product, "qty": "10", "unit_cost": po_cost}]})
    await _made(client, f"/procurement/po/{po['id']}/receive", {})
    await _return(client, po["id"], product, "1")

    expected = {"2100": D(po_cost), "1200": D("-50")} | ({"5002": difference} if difference else {})
    assert await _journals(db, tenant, "purchase_return") == [expected]
    await _check_sources(db, tenant)


async def test_goods_returned_after_the_order_was_paid_in_full(shop):  # noqa: F811
    client, db, tenant = shop
    product, supplier = await _product(client), await _supplier(client)
    po = await _received_po(client, supplier, product)
    await _pay(client, supplier, "500", po)
    await _return(client, po, product, "4")
    assert await _balance(db, tenant, "2100") == 200, "the supplier owes it back"
    await _check_sources(db, tenant)


async def test_returning_a_third_of_an_uneven_order(shop):  # noqa: F811
    """Prices that do not divide evenly: the order's total and the books are rounded the same way."""
    client, db, tenant = shop
    product, supplier = await _product(client), await _supplier(client)
    po = await _made(client, "/procurement/po", {"supplier_id": supplier, "po_no": "P1", "lines": [
        {"product_id": product, "qty": "2", "unit_cost": "10.0001"},
        {"product_id": product, "qty": "1", "unit_cost": "9.3333"}]})
    await _made(client, f"/procurement/po/{po['id']}/receive", {})
    for _ in range(3):
        await _return(client, po["id"], product, "1")
        await _check_sources(db, tenant)


@pytest.mark.parametrize("route, kind, journal", [
    *(("adjust", kind, {"5002": D("150"), "1200": D("-150")})
      for kind in ("damage", "expired", "gift_out", "return_out", "out")),
    *(("receive", kind, {"1200": D("150"), "5002": D("-150")}) for kind in ("gift_in", "return_in")),
    *(("receive", kind, {"1200": D("150"), "3000": D("-150")}) for kind in ("receive", "in")),
])
async def test_stock_changed_by_hand(shop, route, kind, journal):  # noqa: F811
    client, db, tenant = shop
    await _product(client)
    body = {"sku": "A", "qty": "3", "type": kind, "request_id": str(uuid4())}
    if route == "receive":
        body["unit_cost"] = "50"
    for _ in range(2):
        await _made(client, f"/inventory/{route}", body)
    assert await _journals(db, tenant, "stock_in", "stock_out") == [journal]
    await _check_sources(db, tenant)


async def test_goods_without_a_cost_post_at_the_average(shop):  # noqa: F811
    client, db, tenant = shop
    await _product(client)
    await _made(client, "/inventory/receive", {"sku": "A", "qty": "3"})
    assert await _journals(db, tenant, "stock_in") == [{"1200": D("150"), "3000": D("-150")}]
    await _check_sources(db, tenant)


@pytest.mark.parametrize("paid_by, code", [
    ("cash", "1000"), ("bank", "1001"), ("wallet", "1002"), ("owner", "3000")])
async def test_goods_received_without_an_order(shop, paid_by, code):  # noqa: F811
    client, db, tenant = shop
    await _product(client)
    body = {"sku": "A", "qty": "3", "unit_cost": "40", "paid_by": paid_by, "request_id": str(uuid4())}
    first = await _made(client, "/inventory/receive", body)
    assert await _made(client, "/inventory/receive", body) == first
    assert await _journals(db, tenant, "stock_in") == [{"1200": D("120"), code: D("-120")}]
    assert await db.fetchval(
        "SELECT paid_by FROM tenant_data.stock_transactions WHERE id = $1", UUID(first["id"])) == paid_by
    for change in ({"paid_by": "bank" if paid_by == "cash" else "cash"}, {"unit_cost": "41"}):
        _refused(await client.post(f"{T}/inventory/receive", json=body | change))
    await _check_sources(db, tenant)


async def test_goods_on_supplier_credit_are_an_order_like_any_other(shop):  # noqa: F811
    client, db, tenant = shop
    product, supplier = await _product(client), await _supplier(client)
    body = {"sku": "A", "qty": "3", "unit_cost": "40", "paid_by": "supplier_credit", "supplier_id": supplier,
            "request_id": str(uuid4())}
    first = await _made(client, "/inventory/receive", body)
    assert await _made(client, "/inventory/receive", body) == first
    _refused(await client.post(f"{T}/inventory/receive", json=body | {"supplier_id": await _supplier(client, "S2")}))

    [po] = (await client.get(f"{T}/procurement/po")).json()
    assert po["po_no"].startswith(f"DR-{shop_today():%y%m%d}-") and len(po["po_no"]) == 16
    assert (po["status"], D(po["total_amount"]), D(po["balance_due"])) == ("received", 120, 120)
    assert [(line["product_id"], D(line["qty"])) for line in po["lines"]] == [(product, 3)]
    assert await _journals(db, tenant, "purchase", "stock_in") == [{"1200": D("120"), "2100": D("-120")}]

    await _return(client, po["id"], product, "1")
    await _pay(client, supplier, "80")
    assert await _balance(db, tenant, "2100") == 0
    await _check_sources(db, tenant)


@pytest.mark.parametrize("change", [
    {"paid_by": "cash", "unit_cost": None}, {"paid_by": "cash", "unit_cost": "0"},
    {"paid_by": "supplier_credit"}, {"paid_by": "cash", "type": "gift_in"}, {"paid_by": "card"}])
async def test_a_delivery_with_missing_or_wrong_payment_details_is_422(shop, change):  # noqa: F811
    client, db, tenant = shop
    await _product(client)
    before = await _count(db, tenant)
    got = await client.post(f"{T}/inventory/receive", json={"sku": "A", "qty": "3", "unit_cost": "40", **change})
    assert got.status_code == 422, got.text
    assert await _count(db, tenant) == before


async def test_goods_from_an_unknown_supplier_are_refused_whole(shop):  # noqa: F811
    client, db, tenant = shop
    await _product(client)
    before = await _count(db, tenant)
    got = await client.post(f"{T}/inventory/receive", json={
        "sku": "A", "qty": "3", "unit_cost": "40", "paid_by": "supplier_credit", "supplier_id": str(uuid4())})
    assert got.status_code == 404, got.text
    assert await _count(db, tenant) == before
    assert await _balance(db, tenant, "1200") == 50000


async def test_a_payment_without_an_order_needs_the_advance_flag_above_what_is_owed(shop):  # noqa: F811
    client, db, tenant = shop
    supplier = await _supplier(client)
    await _received_po(client, supplier, await _product(client))
    await _pay(client, supplier, "500.01", expected=409)
    assert (await _pay(client, supplier, "300"))["is_advance"] is False
    await _pay(client, supplier, "200.01", expected=409)
    assert (await _pay(client, supplier, "250", is_advance=True))["is_advance"] is True
    assert await _balance(db, tenant, "2100") == 50
    await _check_sources(db, tenant)


async def test_an_expense_posts_from_its_account_on_its_day(shop):  # noqa: F811
    client, db, tenant = shop
    rent, day = await _category(db, tenant), shop_today() - timedelta(days=2)
    await _made(client, "/expenses", {"category_id": rent, "amount": "10"})
    body = {"category_id": rent, "amount": "20", "payment_method": "bkash", "expense_date": day.isoformat(),
            "request_id": str(uuid4())}
    for _ in range(2):
        await _made(client, "/expenses", body)
    for change in ({"payment_method": "cash"}, {"expense_date": shop_today().isoformat()}):
        _refused(await client.post(f"{T}/expenses", json=body | change))

    assert await _journals(db, tenant, "expense") == [
        {"5001": D("10"), "1000": D("-10")}, {"5001": D("20"), "1002": D("-20")}]
    dates = await db.fetch(
        "SELECT account_code, entry_date FROM tenant_data.ledger_entries WHERE tenant_id = $1 AND credit > 0", tenant)
    assert dict(dates) == {"1000": shop_today(), "1002": day}
    listed = (await client.get(f"{T}/expenses")).json()["items"]
    assert [(e["payment_method"], e["expense_date"]) for e in listed] == [
        ("cash", shop_today().isoformat()), ("bkash", day.isoformat())]
    late = await client.post(f"{T}/expenses", json={
        "category_id": rent, "amount": "1", "expense_date": (shop_today() + timedelta(days=1)).isoformat()})
    assert late.status_code == 422
    await _check_books(db, tenant)


async def test_transfers_move_money_only(shop):  # noqa: F811
    client, db, tenant = shop
    await _made(client, "/accounts/transfer", {"from_account_code": "3000", "to_account_code": "1000", "amount": "100"})
    await _made(client, "/accounts/transfer", {"from_account_code": "1000", "to_account_code": "1002", "amount": "40"})
    assert await _journals(db, tenant, "transfer") == [
        {"1000": D("100"), "3000": D("-100")}, {"1000": D("-40"), "1002": D("40")}]
    for code in ("1100", "1200", "2100", "4000", "5001", "CASH"):
        for pair in ((code, "1000"), ("1000", code)):
            got = await client.post(f"{T}/accounts/transfer", json={
                "from_account_code": pair[0], "to_account_code": pair[1], "amount": "1"})
            assert got.status_code == 422, got.text
    await _check_books(db, tenant)


async def test_a_branch_transfer_posts_nothing(shop):  # noqa: F811
    client, db, tenant = shop
    await _product(client)
    second = (await _made(client, "/branches", {"name": "Second", "code": "B2"}))["id"]
    before = await _count(db, tenant)
    await _made(client, "/inventory/transfer", {"sku": "A", "qty": "5", "to_branch_id": second})
    assert await _count(db, tenant) == before


async def test_a_purchase_posts_at_the_branch_that_received_it(shop):  # noqa: F811
    client, db, tenant = shop
    product, supplier = await _product(client), await _supplier(client)
    second = (await _made(client, "/branches", {"name": "Second", "code": "B2"}))["id"]
    po = await _made(client, "/procurement/po", {
        "supplier_id": supplier, "po_no": "P1", "lines": [{"product_id": product, "qty": "1", "unit_cost": "50"}]})
    got = await client.post(f"{T}/procurement/po/{po['id']}/receive", headers={"X-Shopper-Branch": second}, json={})
    assert got.status_code == 200, got.text
    assert await db.fetchval(
        "SELECT array_agg(DISTINCT branch_id) FROM tenant_data.ledger_entries"
        " WHERE tenant_id = $1 AND reference_type = 'purchase'", tenant) == [UUID(second)]


async def test_stock_and_payables_match_their_sources_after_a_mixed_run(shop):  # noqa: F811
    client, db, tenant = shop
    product, supplier = await _product(client), await _supplier(client)
    po = await _made(client, "/procurement/po", {"supplier_id": supplier, "po_no": "P1", "lines": [
        {"product_id": product, "qty": "7", "unit_cost": "33.3333"}]})
    await _made(client, f"/procurement/po/{po['id']}/receive", {})
    await _made(client, "/inventory/adjust", {"sku": "A", "qty": "998", "type": "damage"})
    await _check_sources(db, tenant)

    # From here on, goods leave at a mix of 50 and 33.3333.
    invoice = await _issued(client, product, qty="3")
    await _sell(client, db, _order(product, qty=2))
    await _check_sources(db, tenant)
    back = await client.post(f"{INVOICES}/returns", json={
        "invoice_id": invoice, "reason": "x", "items": [{"product_id": product, "qty": "2"}]})
    assert back.status_code == 201, back.text
    await _made(client, "/inventory/receive", {
        "sku": "A", "qty": "5", "unit_cost": "41.25", "paid_by": "supplier_credit", "supplier_id": supplier})
    await _made(client, "/inventory/receive", {"sku": "A", "qty": "2", "unit_cost": "39.99", "paid_by": "cash"})
    await _made(client, "/inventory/receive", {"sku": "A", "qty": "1", "unit_cost": "10", "type": "gift_in"})
    await _return(client, po["id"], product, "3")
    await _pay(client, supplier, "100", po["id"])
    await _pay(client, supplier, "50", payment_method="nagad")
    assert (await client.post(f"{INVOICES}/{await _issued(client, product)}/cancel")).status_code == 200
    await _check_sources(db, tenant)
