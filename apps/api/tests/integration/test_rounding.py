"""Rounding of lines and bills as a shop setting (D33), on the scratch database."""

from __future__ import annotations

import os
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

import pytest

from core.clock import shop_today
from scripts.check_books import check_shop
from tests.integration.test_invoice_money import INVOICES, _pay
from tests.integration.test_ledger_purchases import _pay as _pay_supplier
from tests.integration.test_pos_e2e import live_settings  # noqa: F401
from tests.integration.test_repeated_requests import _made, _supplier
from tests.integration.test_sale_integrity import _return, shop  # noqa: F401
from tests.integration.test_staff_access import _staff

pytestmark = pytest.mark.skipif(
    not (
        os.getenv("INTEGRATION_TEST") == "1"
        and os.getenv("MIGRATE_DATABASE_URL")
        and os.getenv("DATABASE_URL")
    ),
    reason="Set INTEGRATION_TEST=1, MIGRATE_DATABASE_URL and DATABASE_URL to run the rounding checks",
)

T = "/v1/tenant"
D = Decimal
MIGRATION = Path(__file__).resolve().parents[4] / "database" / "migrations" / "055_rounding_in_sales.sql"


async def _set(client, headers=None, expected=200, **decimals):
    got = await client.patch(f"{T}/settings", json=decimals, headers=headers)
    assert got.status_code == expected, got.text
    return got.json()


async def _goods(client, *prices, vat="0") -> list[str]:
    return [(await _made(client, "/products", {
        "sku": f"R{n}", "name_en": f"R{n}", "name_bn": f"R{n}", "buy_price": "5", "sell_price": price,
        "vat_rate_pct": vat, "stock_quantity": 100}))["id"] for n, price in enumerate(prices)]


async def _web(client, goods, prices, vat="0", issue=True, **extra) -> dict:
    made = await _made(client, "/invoices", {
        "invoice_no": f"R-{uuid4().hex[:8]}", **extra,
        "lines": [{"product_id": product, "description": "R", "qty": "1", "unit_price": price, "vat_rate_pct": vat}
                  for product, price in zip(goods, prices, strict=True)]})
    if issue:
        assert (await client.post(f"{INVOICES}/{made['id']}/issue")).status_code == 200
    return made


def _till(product, price="34.27", total="34.27", subtotal=None, **extra) -> dict:
    """One piece without VAT, paid in full."""
    return {
        "id": str(uuid4()), "orderNumber": uuid4().hex[:12], "subtotal": subtotal or price, "taxAmount": "0",
        "total": total, "amountPaid": total,
        "items": [{"productId": product, "productName": "R", "quantity": "1", "unitPrice": price,
                   "vatRatePct": "0", "vatAmount": "0"}], **extra}


async def _punch(client, order) -> dict:
    got = await client.post(f"{T}/pos/offline-punch", json=[order])
    assert got.status_code == 200, got.text
    return got.json()


async def _booked(db, tenant, code) -> D:
    """Debits less credits of an account."""
    return await db.fetchval(
        "SELECT COALESCE(SUM(COALESCE(debit, 0) - COALESCE(credit, 0)), 0) FROM tenant_data.ledger_entries"
        " WHERE tenant_id = $1 AND account_code = $2", tenant, code)


async def _row(db, invoice_id):
    return await db.fetchrow(
        "SELECT total_amount, rounding, balance_due, amount_paid FROM tenant_data.invoices WHERE id = $1::uuid",
        str(invoice_id))


async def test_a_new_shop_rounds_to_whole_paisa(shop):  # noqa: F811
    client, db, tenant = shop
    now = (await client.get(f"{T}/settings")).json()
    assert [now[f"{kind}_decimals"] for kind in ("sale_line", "purchase_line", "bill_total")] == [2, 2, 2]
    made = await _web(client, await _goods(client, "34.27"), ["34.27"])
    assert (D(made["total_amount"]), D(made["rounding"])) == (D("34.27"), 0)
    assert await _booked(db, tenant, "4000") == D("-34.27")
    assert await check_shop(db, tenant) == []


@pytest.mark.parametrize("parts", [1, 2])
async def test_a_bill_of_34_27_is_34_and_a_full_return_ends_at_zero(shop, parts):  # noqa: F811
    client, db, tenant = shop
    prices = ["34.27"] if parts == 1 else ["20.00", "14.27"]
    goods = await _goods(client, *prices)
    await _set(client, bill_total_decimals=0)

    made = await _web(client, goods, prices)
    assert (D(made["total_amount"]), D(made["rounding"])) == (34, D("-0.27"))
    # The rounding is inside sales income.
    assert await _booked(db, tenant, "4000") == -34
    paid = await _pay(client, made["id"], "34")
    assert paid.status_code in (200, 201), paid.text
    assert (await _row(db, made["id"]))["balance_due"] == 0
    assert await check_shop(db, tenant) == []

    day = shop_today().isoformat()
    report = (await client.get(f"{T}/books/profit-loss", params={"date_from": day, "date_to": day})).json()
    assert D(report["sales"]) == 34, report

    for product in goods:
        await _return(client, made["id"], product, "1")
        assert await check_shop(db, tenant) == []
    assert (await _row(db, made["id"]))["total_amount"] == 0
    assert await _booked(db, tenant, "4000") == 0


async def test_a_part_worth_more_than_the_rounded_bill_can_be_returned(shop):  # noqa: F811
    client, db, tenant = shop
    goods = await _goods(client, "34.20", "0.07")
    await _set(client, bill_total_decimals=0)
    made = await _web(client, goods, ["34.20", "0.07"])
    assert D(made["total_amount"]) == 34

    await _return(client, made["id"], goods[0], "1")
    assert (await _row(db, made["id"]))["total_amount"] == 0
    assert await check_shop(db, tenant) == []
    await _return(client, made["id"], goods[1], "1")
    assert (await _row(db, made["id"]))["total_amount"] == 0
    assert await _booked(db, tenant, "4000") == 0
    assert await check_shop(db, tenant) == []


async def test_a_bill_rounded_up_is_income_and_a_cancel_reverses_it(shop):  # noqa: F811
    client, db, tenant = shop
    goods = await _goods(client, "33.73")
    await _set(client, bill_total_decimals=0)
    made = await _web(client, goods, ["33.73"])
    assert (D(made["total_amount"]), D(made["rounding"])) == (34, D("0.27"))
    assert await _booked(db, tenant, "4000") == -34

    assert (await client.post(f"{INVOICES}/{made['id']}/cancel")).status_code == 200
    assert await _booked(db, tenant, "4000") == 0
    assert await check_shop(db, tenant) == []


async def test_vat_keeps_two_decimals_and_leaves_out_the_rounding(shop):  # noqa: F811
    client, db, tenant = shop
    goods = await _goods(client, "34.27", vat="7.5")
    await _set(client, sale_line_decimals=0, bill_total_decimals=0)
    made = await _web(client, goods, ["34.27"], vat="7.5")
    # The line is 34, its VAT 2.55, the bill 36.55.
    assert (D(made["total_vat"]), D(made["total_amount"]), D(made["rounding"])) == (D("2.55"), 37, D("0.45"))
    register = await db.fetchrow(
        "SELECT SUM(taxable_value) AS taxable, SUM(vat_amount) AS vat FROM tenant_data.vat_sales_register_lines"
        " WHERE tenant_id = $1", tenant)
    assert tuple(register) == (34, D("2.55"))
    assert await _booked(db, tenant, "2200") == D("-2.55")
    assert await check_shop(db, tenant) == []


async def test_a_draft_keeps_the_amounts_it_was_saved_with(shop):  # noqa: F811
    client, db, tenant = shop
    goods = await _goods(client, "34.27")
    draft = await _web(client, goods, ["34.27"], issue=False)
    await _set(client, sale_line_decimals=0, bill_total_decimals=0)
    assert (await client.post(f"{INVOICES}/{draft['id']}/issue")).status_code == 200
    after = await _row(db, draft["id"])
    assert (after["total_amount"], after["rounding"]) == (D("34.27"), 0)
    assert await check_shop(db, tenant) == []


async def test_the_till_is_checked_by_what_its_order_carries(shop):  # noqa: F811
    client, db, tenant = shop
    [product] = await _goods(client, "34.27")
    await _set(client, bill_total_decimals=0)
    sync = (await client.get(f"{T}/pos/sync")).json()
    assert (sync["sale_line_decimals"], sync["bill_total_decimals"]) == (2, 0)

    # An old till sends no decimals.
    assert (await _punch(client, _till(product)))["rejected"] == []
    rounded = {"total": "34", "totalDecimals": 0, "rounding": "-0.27"}
    order = _till(product, **rounded)
    assert (await _punch(client, order))["rejected"] == []
    sale = await db.fetchrow(
        "SELECT total_amount, rounding, balance_due FROM tenant_data.invoices WHERE source_order_id = $1", order["id"])
    assert tuple(sale) == (34, D("-0.27"), 0)

    # Sold before the shop changed its setting, sent after it.
    await _set(client, bill_total_decimals=2)
    assert (await _punch(client, _till(product, **rounded)))["rejected"] == []
    whole_line = _till(product, subtotal="34", total="34", lineDecimals=0)
    assert (await _punch(client, whole_line))["rejected"] == []

    for wrong in ({"rounding": "-0.26"}, {"rounding": "0"}, {"total": "35"}, {"totalDecimals": 2}):
        answer = await client.post(f"{T}/pos/offline-punch", json=[_till(product, **{**rounded, **wrong})])
        assert answer.status_code == 422 or answer.json()["rejected"], f"{wrong}: {answer.text}"
    assert await check_shop(db, tenant) == []


async def test_a_purchase_line_in_whole_taka_can_be_paid_off(shop):  # noqa: F811
    client, db, tenant = shop
    [product] = await _goods(client, "50")
    before = await _booked(db, tenant, "5002")
    await _set(client, purchase_line_decimals=0, bill_total_decimals=0)
    supplier = await _supplier(client)
    order = await _made(client, "/procurement/po", {
        "supplier_id": supplier, "po_no": "R-1", "lines": [{"product_id": product, "qty": "1", "unit_cost": "34.27"}]})
    assert D(order["total_amount"]) == 34
    # The order keeps its amount after a change.
    await _set(client, purchase_line_decimals=2)
    await _made(client, f"/procurement/po/{order['id']}/receive", {})
    assert await check_shop(db, tenant) == []

    await _pay_supplier(client, supplier, "34", po=order["id"])
    assert await _booked(db, tenant, "2100") == 0
    assert await _booked(db, tenant, "5002") - before == D("-0.27")
    assert await check_shop(db, tenant) == []


async def test_stock_bought_for_cash_costs_the_rounded_amount(shop):  # noqa: F811
    client, db, tenant = shop
    await _goods(client, "50")
    await _set(client, purchase_line_decimals=0)
    before = await _booked(db, tenant, "1000")
    await _made(client, "/inventory/receive", {
        "sku": "R0", "qty": "1", "unit_cost": "34.27", "paid_by": "cash", "request_id": str(uuid4())})
    assert await _booked(db, tenant, "1000") - before == -34
    assert await check_shop(db, tenant) == []


async def test_papers_show_rounding_only_when_there_is_some(shop):  # noqa: F811
    client, _db, _tenant = shop
    goods = await _goods(client, "34.27")
    exact = await _web(client, goods, ["34.27"])
    await _set(client, bill_total_decimals=0)
    rounded = await _web(client, goods, ["34.27"])
    for invoice, shown in ((exact, False), (rounded, True)):
        for lang, word in (("en", "ROUNDING"), ("bn", "রাউন্ডিং")):
            text = (await client.get(f"{T}/receipts/{invoice['id']}", params={"lang": lang})).text
            assert (word in text) is shown, text
        for path in (f"{T}/receipts/{invoice['id']}/pdf", f"{INVOICES}/{invoice['id']}/mushak"):
            paper = await client.get(path)
            assert paper.status_code == 200 and paper.content.startswith(b"%PDF"), path


async def test_who_may_change_it_and_to_what(shop):  # noqa: F811
    client, _db, _tenant = shop
    for name in ("sale_line_decimals", "purchase_line_decimals", "bill_total_decimals"):
        await _set(client, expected=422, **{name: 3})
        await _set(client, expected=422, **{name: -1})
    _id, _name, cashier = await _staff(client, "cashier")
    await _set(client, headers=cashier, expected=403, bill_total_decimals=0)
    _id, _name, manager = await _staff(client, "manager")
    assert (await _set(client, headers=manager, bill_total_decimals=0))["bill_total_decimals"] == 0


async def test_055_moves_the_old_rounding_account_into_sales(shop):  # noqa: F811
    client, db, tenant = shop
    goods = await _goods(client, "34.27")
    await _set(client, bill_total_decimals=0)
    await _web(client, goods, ["34.27"])
    # As the API of 054 booked it: 34.27 of sales and 0.27 of rounding.
    await db.execute(
        "INSERT INTO tenant_data.accounts (tenant_id, code, name_en, name_bn, account_type, is_system)"
        " VALUES ($1, '5003', 'Rounding', 'Rounding', 'expense', true)", tenant)
    await db.execute(
        "INSERT INTO tenant_data.ledger_entries (tenant_id, journal_id, entry_date, reference_type, reference_id,"
        " branch_id, account_code, debit, credit)"
        " SELECT e.tenant_id, e.journal_id, e.entry_date, e.reference_type, e.reference_id, e.branch_id,"
        " l.code, l.debit, l.credit FROM tenant_data.ledger_entries e,"
        " (VALUES ('5003', 0.27, 0), ('4000', 0, 0.27)) AS l (code, debit, credit)"
        " WHERE e.tenant_id = $1 AND e.reference_type = 'sale' AND e.account_code = '4000'", tenant)
    assert (await _booked(db, tenant, "4000"), await _booked(db, tenant, "5003")) == (D("-34.27"), D("0.27"))
    assert await check_shop(db, tenant) == []

    for _ in range(2):
        await db.execute(MIGRATION.read_text(encoding="utf-8"))
        assert (await _booked(db, tenant, "4000"), await _booked(db, tenant, "5003")) == (-34, 0)
        assert not await db.fetchval(
            "SELECT COUNT(*) FROM tenant_data.accounts WHERE tenant_id = $1 AND code = '5003'", tenant)
        assert await check_shop(db, tenant) == []
