"""Trial balance, profit and loss, balance sheet and cash book, on the scratch database. Amounts are worked out by hand."""

from __future__ import annotations

import io
import os
from datetime import timedelta
from decimal import Decimal
from uuid import uuid4

import openpyxl
import pytest

from core.clock import shop_today
from tests.integration.test_invoice_money import INVOICES, _collect, _customer, _pay, _refund
from tests.integration.test_ledger_purchases import _pay as _pay_supplier
from tests.integration.test_ledger_purchases import _return
from tests.integration.test_ledger_sales import _balance, _issued
from tests.integration.test_pos_e2e import live_settings  # noqa: F401
from tests.integration.test_repeated_requests import _category, _made, _received_po, _supplier
from tests.integration.test_sale_integrity import _order, _product, _sell, shop  # noqa: F401

pytestmark = pytest.mark.skipif(
    not (
        os.getenv("INTEGRATION_TEST") == "1"
        and os.getenv("MIGRATE_DATABASE_URL")
        and os.getenv("DATABASE_URL")
    ),
    reason="Set INTEGRATION_TEST=1, MIGRATE_DATABASE_URL and DATABASE_URL to run the books checks",
)

T = "/v1/tenant"
D = Decimal
REPORTS = ("trial-balance", "profit-loss", "balance-sheet", "ledger")


async def _book(client, report, days_ago=0, until=0, expected=200, **params):
    """A report from `days_ago` days ago until `until` days ago."""
    today = shop_today()
    got = await client.get(f"{T}/books/{report}", params={
        "date_from": str(today - timedelta(days=days_ago)), "date_to": str(today - timedelta(days=until)), **params})
    assert got.status_code == expected, got.text
    return got.json() if params.get("format") != "xlsx" else got


async def _sheet(client, report, **params):
    got = await _book(client, report, format="xlsx", **params)
    assert f"{report.replace('-', '_')}_" in got.headers["content-disposition"]
    return list(openpyxl.load_workbook(io.BytesIO(got.content)).active.iter_rows(values_only=True))


def _amounts(rows) -> dict:
    return {row["code"]: D(row["amount"]) for row in rows}


async def _till_sale(client, db, product, days_ago):
    """Two of 89.90, 10 off, VAT 13.48: income 169.80. The goods cost 100. Paid 100 by bKash."""
    sold_on = shop_today() - timedelta(days=days_ago)
    await _sell(client, db, _order(product, qty=2, paid="100") | {
        "paymentMethod": "bkash", "createdAt": f"{sold_on}T10:00:00", "discount": "10", "total": "183.28"})


async def _expense(client, category, amount, days_ago=0, **extra):
    await _made(client, "/expenses", {
        "category_id": category, "amount": amount, "expense_date": str(shop_today() - timedelta(days=days_ago)), **extra})


async def _mixed_run(client, db, tenant) -> str:
    """The events of T1 and T2, on several days and at two branches. Returns the second branch."""
    product, supplier, rahim = await _product(client), await _supplier(client), await _customer(client, "RAHIM")
    second = (await _made(client, "/branches", {"name": "Second", "code": "B2"}))["id"]
    await _till_sale(client, db, product, 3)
    invoice = await _issued(client, product)
    there = await client.post(f"{INVOICES}/{invoice}/payments", headers={"X-Shopper-Branch": second}, json={
        "amount": "105", "payment_method": "cash", "request_id": str(uuid4())})
    assert there.status_code == 201, there.text
    assert (await _collect(client, rahim, invoice, "99.25")).status_code == 201
    back = await client.post(f"{INVOICES}/returns", json={
        "invoice_id": invoice, "reason": "x", "items": [{"product_id": product, "qty": "1"}]})
    assert back.status_code == 201, back.text
    assert (await _refund(client, invoice, "50")).status_code == 201
    assert (await client.post(f"{INVOICES}/{await _issued(client, product)}/cancel")).status_code == 200
    po = await _received_po(client, supplier, product)
    await _pay_supplier(client, supplier, "200", po, payment_method="bank")
    await _return(client, po, product, "3")
    await _made(client, "/inventory/adjust", {"sku": "A", "qty": "3", "type": "damage"})
    await _made(client, "/inventory/receive", {"sku": "A", "qty": "2", "unit_cost": "39.9999", "paid_by": "cash"})
    await _expense(client, await _category(db, tenant), "20", 2, payment_method="nagad")
    await _made(client, "/accounts/transfer", {"from_account_code": "3000", "to_account_code": "1000", "amount": "500"})
    return second


async def test_the_books_balance_after_a_mixed_run(shop):  # noqa: F811
    client, db, tenant = shop
    second = await _mixed_run(client, db, tenant)
    main = await db.fetchval("SELECT id FROM tenant_data.branches WHERE tenant_id = $1 AND is_main", tenant)

    for branch in ({}, {"branch_id": str(main)}, {"branch_id": second}):
        for days_ago, until in ((0, 0), (3, 0), (3, 1), (2, 2)):
            trial = await _book(client, "trial-balance", days_ago, until, **branch)
            totals = {key: D(value) for key, value in trial["totals"].items()}
            assert totals["opening"] == 0
            assert totals["debit"] == totals["credit"]
            assert totals["closing_debit"] == totals["closing_credit"]
            for key, total in totals.items():
                assert sum(D(row[key]) for row in trial["accounts"]) == total

            sheet = await _book(client, "balance-sheet", days_ago, until, **branch)
            assert D(sheet["total_assets"]) == D(sheet["total_liabilities"]) + D(sheet["total_equity"])
            profit = await _book(client, "profit-loss", days_ago, until, **branch)
            assert D(sheet["period_profit"]) == D(profit["net_profit"])
        assert trial["accounts"] or branch == {"branch_id": second}, "nothing was read"

    # The whole shop's closing balances are the stored ones.
    trial = await _book(client, "trial-balance", 3)
    assert "1900" not in {row["code"] for row in trial["accounts"] if D(row["closing_debit"]) or D(row["closing_credit"])}
    for row in trial["accounts"]:
        assert D(row["closing_debit"]) - D(row["closing_credit"]) == await _balance(db, tenant, row["code"])
    # 105 was taken in the second branch for the main one.
    there = await _book(client, "trial-balance", branch_id=second)
    assert {r["code"]: D(r["closing_debit"]) - D(r["closing_credit"]) for r in there["accounts"]} == {
        "1000": 105, "1900": -105}


async def _worked_example(client, db, tenant):
    product = await _product(client)
    await _till_sale(client, db, product, 3)  # 169.80 less 100
    invoice = await _issued(client, product)  # 190 less 100
    back = await client.post(f"{INVOICES}/returns", json={  # half of it comes back
        "invoice_id": invoice, "reason": "x", "items": [{"product_id": product, "qty": "1"}]})
    assert back.status_code == 201, back.text
    await _expense(client, await _category(db, tenant, "Tea"), "5.50", 2, payment_method="bkash")
    rent = await _category(db, tenant, "Rent")
    await _expense(client, rent, "10")
    await _expense(client, rent, "20")
    await _made(client, "/inventory/adjust", {"sku": "A", "qty": "3", "type": "damage"})
    await _made(client, "/inventory/receive", {"sku": "A", "qty": "1", "unit_cost": "50", "type": "gift_in"})


async def test_a_profit_and_loss_worked_by_hand(shop):  # noqa: F811
    client, db, tenant = shop
    await _worked_example(client, db, tenant)

    def figures(report):
        return [D(report[key]) for key in (
            "sales", "cost_of_goods", "gross_profit", "expenses_total", "stock_loss", "net_profit")]

    today = await _book(client, "profit-loss")
    assert figures(today) == [95, 50, 45, 30, 100, -85]
    assert [(e["name_en"], D(e["amount"])) for e in today["expenses"]] == [("Rent", 30)]

    whole = await _book(client, "profit-loss", 3)
    assert figures(whole) == [D("264.80"), 150, D("114.80"), D("35.50"), 100, D("-20.70")]
    assert [(e["name_en"], D(e["amount"])) for e in whole["expenses"]] == [("Rent", 30), ("Tea", D("5.50"))]

    # An expense line without its record still counts.
    await db.execute(
        "INSERT INTO tenant_data.ledger_entries (tenant_id, account_code, debit, entry_date, reference_type)"
        " VALUES ($1, '5001', 7, $2, 'expense')", tenant, shop_today())
    other = await _book(client, "profit-loss")
    assert [(e["category_id"], D(e["amount"])) for e in other["expenses"]][1:] == [(None, 7)]
    assert D(other["net_profit"]) == -92


async def test_a_balance_sheet_worked_by_hand(shop):  # noqa: F811
    client, db, tenant = shop
    await _worked_example(client, db, tenant)

    sheet = await _book(client, "balance-sheet")
    # Stock: 1000 - 2 - 2 + 1 - 3 + 1 pieces at 50. Owed: 83.28 and half of 204.25 (D44). Paid: 30 cash, 5.50 of the 100.
    assert _amounts(sheet["assets"]) == {"1000": -30, "1002": D("94.50"), "1100": D("185.40"), "1200": 49750}
    assert _amounts(sheet["liabilities"]) == {"2200": D("20.60")}
    assert _amounts(sheet["equity"]) == {"3000": 50000}
    assert (D(sheet["earlier_profit"]), D(sheet["period_profit"])) == (D("64.30"), -85)
    assert D(sheet["total_assets"]) == D("49999.90")
    assert (D(sheet["total_liabilities"]), D(sheet["total_equity"])) == (D("20.60"), D("49979.30"))

    # Before today nothing was damaged, and the goods had not been entered yet.
    before = await _book(client, "balance-sheet", 3, 1)
    assert _amounts(before["assets"]) == {"1002": D("94.50"), "1100": D("83.28"), "1200": -100}
    assert (D(before["earlier_profit"]), D(before["period_profit"])) == (0, D("64.30"))


async def test_the_cash_book(shop):  # noqa: F811
    client, db, tenant = shop
    rent = await _category(db, tenant)
    invoice = await _issued(client, await _product(client))
    await _made(client, "/accounts/transfer", {
        "from_account_code": "3000", "to_account_code": "1000", "amount": "100", "description": "From my pocket"})
    await _expense(client, rent, "10")
    assert (await _pay(client, invoice, "40")).status_code == 201
    await _expense(client, rent, "20", 2)
    await _expense(client, rent, "99", payment_method="bank")

    book = await _book(client, "ledger")
    assert (book["account_code"], book["name_en"], book["line_count"]) == ("1000", "Cash", 3)
    assert [D(book[key]) for key in ("opening", "debit", "credit", "closing")] == [-20, 140, 10, 110]
    assert [(line["reference_type"], D(line["debit"]), D(line["credit"]), D(line["balance"]))
            for line in book["lines"]] == [
        ("transfer", 100, 0, 80), ("expense", 0, 10, 70), ("payment", 40, 0, 110)]
    assert book["lines"][0]["description"] == "From my pocket"
    assert D(book["closing"]) == await _balance(db, tenant, "1000")

    # A page keeps the totals of the whole range and the running balance.
    page = await _book(client, "ledger", 2, limit=2, offset=1)
    assert [D(page[key]) for key in ("opening", "closing")] == [0, 110]
    assert (page["line_count"], [D(line["balance"]) for line in page["lines"]]) == (4, [80, 70])
    empty = await _book(client, "ledger", 1, 1)
    assert (D(empty["opening"]), D(empty["closing"]), empty["lines"]) == (-20, -20, [])

    bank = await _book(client, "ledger", account="1001")
    assert [D(line["balance"]) for line in bank["lines"]] == [-99]
    await _book(client, "ledger", account="9999", expected=404)

    rows = await _sheet(client, "ledger", limit=1)
    assert [row[-1] for row in rows[1:]] == [-20, 80, 70, 110, 110], "opening, every line, closing"


async def test_old_lines_without_a_branch_belong_to_the_main_one(shop):  # noqa: F811
    client, db, tenant = shop
    second = (await _made(client, "/branches", {"name": "Second", "code": "B2"}))["id"]
    main = await db.fetchval("SELECT id FROM tenant_data.branches WHERE tenant_id = $1 AND is_main", tenant)
    for code, debit, credit in (("1000", 30, 0), ("3000", 0, 30)):
        await db.execute(
            "INSERT INTO tenant_data.ledger_entries (tenant_id, account_code, debit, credit, entry_date)"
            " VALUES ($1, $2, $3, $4, $5)", tenant, code, D(debit), D(credit), shop_today())
    for branch, cash in ((str(main), 30), (second, 0)):
        assert D((await _book(client, "ledger", branch_id=branch))["closing"]) == cash
    # A closed branch keeps its history.
    assert (await client.patch(f"{T}/branches/{second}", json={"is_active": False})).status_code == 200
    assert (await _book(client, "trial-balance", branch_id=second))["accounts"] == []


async def test_the_files_hold_the_same_numbers(shop):  # noqa: F811
    client, db, tenant = shop
    await _worked_example(client, db, tenant)

    trial = await _book(client, "trial-balance", 3)
    rows = await _sheet(client, "trial-balance", days_ago=3)
    assert len(rows) == len(trial["accounts"]) + 2
    assert [D(str(v)) for v in rows[-1][2:]] == [D(v) for v in trial["totals"].values()]

    profit = {row[0]: row[1] for row in await _sheet(client, "profit-loss", days_ago=3)}
    assert profit["Sales, without VAT"] == 264.8 and profit["Rent"] == -30 and profit["Net profit"] == -20.7
    sheet = {row[0]: row[1] for row in await _sheet(client, "balance-sheet")}
    assert sheet["Total assets"] == sheet["Total liabilities and equity"] == 49999.9


@pytest.mark.parametrize("report", REPORTS)
async def test_wrong_dates_and_branches_are_refused(shop, report):  # noqa: F811
    client, _db, _tenant = shop
    await _book(client, report, 0, 1, expected=422)
    await _book(client, report, branch_id=str(uuid4()), expected=404)
    await _book(client, report, branch_id="main", expected=422)
    # Only the lines of an account are limited: a year of totals is one page.
    await _book(client, report, 365)
    await _book(client, report, 366, expected=422 if report == "ledger" else 200)
