"""Statements, credit limits and opening dues of customers and suppliers, on the scratch database."""

from __future__ import annotations

import asyncio
import os
from datetime import timedelta
from decimal import Decimal
from uuid import UUID, uuid4

import pytest

from core.clock import shop_today
from tests.integration.test_invoice_money import (
    COLLECTIONS, INVOICES, _collect, _customer, _get, _invoice, _pay, _refund, _state,
)
from tests.integration.test_ledger_purchases import _check_sources, _return as _send_back
from tests.integration.test_ledger_purchases import _pay as _pay_supplier
from tests.integration.test_ledger_sales import _balance, _check_books, _count, _journals, _owed
from tests.integration.test_pos_e2e import live_settings  # noqa: F401
from tests.integration.test_repeated_requests import _made, _received_po, _refused, _supplier
from tests.integration.test_sale_integrity import _order, _product, _return, _sell, shop  # noqa: F401
from tests.integration.test_staff_access import _staff

pytestmark = pytest.mark.skipif(
    not (
        os.getenv("INTEGRATION_TEST") == "1"
        and os.getenv("MIGRATE_DATABASE_URL")
        and os.getenv("DATABASE_URL")
    ),
    reason="Set INTEGRATION_TEST=1, MIGRATE_DATABASE_URL and DATABASE_URL to run the credit checks",
)

T = "/v1/tenant"
D = Decimal
ROLES = ("cashier", "accountant", "manager", "admin")


async def _terms(client, customer, headers=None, expected=200, **terms):
    got = await client.patch(f"{T}/customers/{customer}", json=terms, headers=headers)
    assert got.status_code == expected, got.text
    return got.json()


async def _default(client, limit):
    got = await client.patch(f"{T}/settings", json={"default_credit_limit": limit})
    assert got.status_code == 200, got.text
    return got.json()


async def _issue(client, invoice, pay=None, request_id=None, headers=None, method="cash", **extra):
    body = dict(extra)
    if pay is not None:
        body["payment"] = {"amount": pay, "payment_method": method, "request_id": request_id or str(uuid4())}
    return await client.post(f"{INVOICES}/{invoice['id']}/issue", json=body, headers=headers)


async def _draft(client, product, customer, qty="1"):
    return await _invoice(client, product, qty=qty, issue=False, customer=customer)


async def _open(client, kind, party, amount, expected=200, headers=None, **extra):
    got = await client.post(f"{T}/{kind}/{party}/opening-due", headers=headers, json={
        "amount": amount, "request_id": str(uuid4()), **extra})
    assert got.status_code == expected, got.text
    return got.json()


async def _listed(client, kind, party) -> dict:
    rows = (await client.get(f"{T}/{kind}")).json()
    return next(row for row in (rows["items"] if kind == "suppliers" else rows) if row["id"] == party)


async def _statement(client, kind, party, start=None, end=None, **params):
    today = shop_today()
    got = await client.get(f"{T}/{kind}/{party}/statement", params={
        "date_from": (start or today - timedelta(days=60)).isoformat(), "date_to": (end or today).isoformat(), **params})
    assert got.status_code == 200, got.text
    return got.json() if "format" not in params else got


def _lines(statement) -> list[tuple]:
    return [(l["kind"], D(l["charge"]) - D(l["credit"]), D(l["balance"])) for l in statement["lines"]]


async def _live(db, invoice) -> dict:
    return dict(await db.fetchrow("SELECT * FROM tenant_data.invoices WHERE id = $1", UUID(invoice["id"])))


# The limit when an invoice is issued.


async def test_the_unpaid_part_counts_and_a_manager_may_allow_more(shop):  # noqa: F811
    client, db, tenant = shop
    product, customer = await _product(client), await _customer(client, "C1")
    await _terms(client, customer, credit_limit="150")
    _id, _name, cashier = await _staff(client, "cashier")
    _id, _name, manager = await _staff(client, "manager")

    assert (await _issue(client, await _draft(client, product, customer), headers=cashier)).status_code == 200
    second = await _draft(client, product, customer)
    before = await _count(db, tenant)
    for headers in (cashier, manager):
        refused = await _issue(client, second, headers=headers)
        assert refused.status_code == 409, refused.text
        detail = refused.json()["detail"]
        assert (detail["code"], D(detail["owed"]), D(detail["unpaid"]), D(detail["limit"])) == (
            "credit_limit", 100, 100, 150)
        assert detail["message"]
    # Part paid, but the rest is still too much; then exactly at the limit.
    assert (await _issue(client, second, pay="49.99", headers=cashier)).status_code == 409
    assert (await _issue(client, second, headers=cashier, over_limit=True)).status_code == 403
    assert (await _live(db, second))["status"] == "draft" and await _count(db, tenant) == before
    paid = await _issue(client, second, pay="50", headers=cashier, method="bkash")
    assert paid.status_code == 200, paid.text
    assert _state(paid.json()) == ("partially_paid", 50, 50) and paid.json()["over_credit_limit"] is False
    assert await _journals(db, tenant, "payment") == [{"1002": D("50"), "1100": D("-50")}]

    third = await _draft(client, product, customer)
    allowed = await _issue(client, third, headers=manager, over_limit=True)
    assert allowed.status_code == 200, allowed.text
    assert allowed.json()["over_credit_limit"] is True
    assert D((await _listed(client, "customers", customer))["total_due"]) == 250
    assert await _balance(db, tenant, "1100") == 250 == await _owed(db, tenant)
    await _check_books(db, tenant)


async def test_who_pays_in_full_is_never_stopped(shop):  # noqa: F811
    client, _db, _tenant = shop
    product, customer = await _product(client), await _customer(client, "C1")
    assert (await _issue(client, await _draft(client, product, customer))).status_code == 200
    # Owes 100, and from now on may owe nothing.
    await _terms(client, customer, credit_allowed=False)
    refused = await _issue(client, await _draft(client, product, customer))
    assert refused.status_code == 409 and D(refused.json()["detail"]["limit"]) == 0
    _id, _name, cashier = await _staff(client, "cashier")
    full = await _issue(client, await _draft(client, product, customer), pay="100", headers=cashier)
    assert full.status_code == 200, full.text
    assert _state(full.json()) == ("paid", 100, 0) and full.json()["over_credit_limit"] is False


async def test_an_invoice_without_a_customer_has_no_limit(shop):  # noqa: F811
    client, _db, _tenant = shop
    await _default(client, "0")
    assert (await _issue(client, await _draft(client, await _product(client), None))).status_code == 200


async def test_a_repeated_issue_with_payment_counts_once(shop):  # noqa: F811
    client, db, tenant = shop
    product, customer = await _product(client), await _customer(client, "C1")
    invoice, request = await _draft(client, product, customer), str(uuid4())

    answers = await asyncio.gather(*(_issue(client, invoice, pay="40", request_id=request) for _ in range(2)))
    answers.append(await _issue(client, invoice, pay="40", request_id=request))
    assert [a.status_code for a in answers] == [200, 200, 200], answers[-1].text
    assert {_state(a.json()) for a in answers} == {("partially_paid", D(40), D(60))}
    assert len(await _journals(db, tenant, "sale")) == len(await _journals(db, tenant, "payment")) == 1

    # The same id with other money, another id, or no payment, is not a repeat.
    _refused(await _issue(client, invoice, pay="41", request_id=request))
    _refused(await _issue(client, invoice, pay="40", request_id=request, method="bank"))
    assert (await _issue(client, invoice, pay="40")).status_code == 409
    assert (await _issue(client, invoice)).status_code == 409
    # The same id on another draft issues nothing.
    other = await _draft(client, product, customer)
    _refused(await _issue(client, other, pay="40", request_id=request))
    assert (await _live(db, other))["status"] == "draft"


async def test_issue_and_payment_are_saved_together_or_not_at_all(shop):  # noqa: F811
    client, db, tenant = shop
    product = await _product(client)
    invoice, before = await _draft(client, product, None), await _count(db, tenant)
    assert (await _issue(client, invoice, pay="100.01")).status_code == 400
    assert (await _live(db, invoice))["status"] == "draft"
    assert await _count(db, tenant) == before
    assert D((await client.get(f"{T}/products/{product}")).json()["stock_quantity"]) == 1000


@pytest.mark.parametrize("default, own, limit", [
    (None, {}, None), ("150", {}, 150), ("0", {}, 0),
    ("150", {"credit_limit": "250"}, 250), ("150", {"credit_limit": "50"}, 50),
    ("150", {"credit_unlimited": True}, None), ("150", {"credit_allowed": False}, 0),
    (None, {"credit_limit": "50"}, 50), (None, {"credit_allowed": False}, 0),
])
async def test_the_customers_own_terms_win_over_the_shops_default(shop, default, own, limit):  # noqa: F811
    client, _db, _tenant = shop
    assert (await client.get(f"{T}/settings")).json()["default_credit_limit"] is None
    product, customer = await _product(client), await _customer(client, "C1")
    if default is not None:
        assert D((await _default(client, default))["default_credit_limit"]) == D(default)
    if own:
        await _terms(client, customer, **own)
    got = await _issue(client, await _draft(client, product, customer, qty="3"))
    if limit is None:
        assert got.status_code == 200, got.text
    else:
        assert got.status_code == 409 and D(got.json()["detail"]["limit"]) == limit


async def test_going_back_to_the_shops_default(shop):  # noqa: F811
    client, _db, _tenant = shop
    customer = await _customer(client, "C1")

    def seen(row):
        return row["credit_allowed"], row["credit_unlimited"], row["credit_limit"] and D(row["credit_limit"])

    assert seen(await _listed(client, "customers", customer)) == (True, False, None)
    assert seen(await _terms(client, customer, credit_unlimited=True)) == (True, True, None)
    # An amount and "no limit" replace each other.
    assert seen(await _terms(client, customer, credit_limit="75.50")) == (True, False, D("75.50"))
    assert seen(await _terms(client, customer, phone="01711000000")) == (True, False, D("75.50"))
    assert seen(await _terms(client, customer, credit_unlimited=True)) == (True, True, None)
    assert seen(await _terms(client, customer, credit_unlimited=False, credit_limit=None)) == (True, False, None)
    for wrong in ({"credit_limit": "-1"}, {"credit_limit": "5", "credit_unlimited": True}, {"credit_allowed": None}):
        await _terms(client, customer, expected=422, **wrong)
    assert (await client.patch(f"{T}/settings", json={"default_credit_limit": "-1"})).status_code == 422
    assert D((await _default(client, "10"))["default_credit_limit"]) == 10
    assert (await _default(client, None))["default_credit_limit"] is None


async def test_two_invoices_at_once_cannot_both_pass_the_limit(shop):  # noqa: F811
    client, db, tenant = shop
    products = [await _product(client, sku) for sku in "ABCD"]
    customer = await _customer(client, "C1")
    await _terms(client, customer, credit_limit="250")
    drafts = [await _draft(client, product, customer) for product in products]
    answers = await asyncio.gather(*(_issue(client, draft) for draft in drafts))
    assert sorted(a.status_code for a in answers) == [200, 200, 409, 409]
    assert await _owed(db, tenant) == 200


@pytest.mark.parametrize("role", ROLES)
async def test_only_managers_set_credit_terms_and_opening_dues(shop, role):  # noqa: F811
    client, db, tenant = shop
    customer, supplier = await _customer(client, "C1"), await _supplier(client)
    _id, _name, auth = await _staff(client, role)
    may = role in ("manager", "admin")
    expected = 200 if may else 403

    for terms in ({"credit_allowed": False}, {"credit_limit": "5"}, {"credit_unlimited": True}):
        await _terms(client, customer, headers=auth, expected=expected, name_en="Changed", **terms)
    made = await client.post(f"{T}/customers", headers=auth, json={"code": "C2", "name_en": "C2", "credit_limit": "5"})
    assert made.status_code == (201 if may else 403), made.text
    await _open(client, "customers", customer, "100", expected=expected, headers=auth)
    await _open(client, "suppliers", supplier, "100", expected=expected, headers=auth)
    assert await _owed(db, tenant) == (100 if may else 0)

    # Every other field stays open, and everyone sees the terms.
    assert (await _terms(client, customer, headers=auth, name_en="New name"))["name_en"] == "New name"
    [row] = [c for c in (await client.get(f"{T}/customers", headers=auth)).json() if c["id"] == customer]
    assert row["credit_unlimited"] is may and D(row["opening_due"]) == (100 if may else 0)


async def test_a_till_sale_is_never_refused_but_flagged(shop):  # noqa: F811
    client, db, _tenant = shop
    product, customer = await _product(client), await _customer(client, "C1")
    await _terms(client, customer, credit_limit="150", nid="1234567890")
    # 96.64 each: the first is inside the limit, the second is not, the third is paid in full.
    sales = [await _sell(client, db, {**_order(product, paid=paid), "customerId": customer})
             for paid in (None, None, "96.64")]
    assert [s["over_credit_limit"] for s in sales] == [False, True, False]
    assert {str(s["customer_id"]) for s in sales} == {customer} and sales[0]["buyer_nid"] == "1234567890"

    today = shop_today().isoformat()
    summary = (await client.get(f"{T}/reports/summary", params={"date_from": today, "date_to": today})).json()
    assert (summary["sales_count"], summary["over_limit_count"]) == (3, 1)
    [flagged] = (await client.get(INVOICES, params={"over_limit": True})).json()
    assert flagged["id"] == str(sales[1]["id"])

    # A customer of nobody: the sale is not saved under someone else's name.
    punch = await client.post(f"{T}/pos/offline-punch", json=[{**_order(product), "customerId": str(uuid4())}])
    assert len(punch.json()["rejected"]) == 1


async def test_tills_and_invoices_of_one_customer_at_once_do_not_deadlock(shop):  # noqa: F811
    client, db, tenant = shop
    a, b, customer = await _product(client, "A"), await _product(client, "B"), await _customer(client, "C1")
    drafts = [await _draft(client, p, customer) for p in (a, b, a, b)]
    batches = [[{**_order(p), "customerId": customer} for p in pair] for pair in ((a, b), (b, a), (a, b))]
    answers = await asyncio.gather(
        *(_issue(client, d, pay="10") for d in drafts),
        *(client.post(f"{T}/pos/offline-punch", json=batch) for batch in batches),
        _open(client, "customers", customer, "50"))
    assert [r.status_code for r in answers[:4]] == [200] * 4
    assert [r.json()["rejected"] for r in answers[4:7]] == [[], [], []]
    assert await _balance(db, tenant, "1100") == await _owed(db, tenant)
    await _check_books(db, tenant)


# Opening dues.


async def test_an_opening_due_is_owed_but_not_sold(shop):  # noqa: F811
    client, db, tenant = shop
    await _product(client)
    customer, day = await _customer(client, "C1"), shop_today() - timedelta(days=40)
    row = await _open(client, "customers", customer, "250000", as_of=day.isoformat())
    assert (D(row["total_due"]), D(row["opening_due"]), row["opening_as_of"], row["oldest_due_date"]) == (
        250000, 250000, day.isoformat(), day.isoformat())
    assert await _journals(db, tenant, "opening_due") == [{"1100": D("250000"), "3000": D("-250000")}]
    assert await db.fetchval(
        "SELECT DISTINCT entry_date FROM tenant_data.ledger_entries WHERE reference_type = 'opening_due'"
        " AND tenant_id = $1", tenant) == day

    span = {"date_from": day.isoformat(), "date_to": shop_today().isoformat()}
    summary = (await client.get(f"{T}/reports/summary", params=span)).json()
    assert (summary["sales_count"], D(summary["sales_total"]), D(summary["due_created"])) == (0, 0, 0)
    by_day = (await client.get(f"{T}/reports/sales-by-day", params=span)).json()["totals"]
    assert (by_day["sales_count"], D(by_day["net_total"]), D(by_day["vat_total"]), D(by_day["due_created"])) == (0, 0, 0, 0)
    vat = (await client.get(f"{T}/reports/vat-register", params={
        "start_date": span["date_from"], "end_date": span["date_to"]})).json()
    high = (await client.get(f"{T}/reports/mushak-6-10", params={"month": day.month, "year": day.year})).json()
    assert vat["lines"] == high["lines"] == []
    profit = (await client.get(f"{T}/books/profit-loss", params=span)).json()
    assert D(profit["sales"]) == 0
    # Only the collection form lists it.
    for params in ({}, {"buyer_missing": True}, {"customer_id": customer}, {"q": "C1"}):
        assert (await client.get(INVOICES, params=params)).json() == [], params
    [due] = (await client.get(INVOICES, params={"customer_id": customer, "unpaid": True})).json()
    assert due["is_opening"] and not due["buyer_number_missing"] and due["status"] == "issued"

    # It is no tax invoice and no sale to cancel or return.
    for path in ("mushak",):
        assert (await client.get(f"{INVOICES}/{due['id']}/{path}")).status_code == 409
    for path in (due["id"], f"{due['id']}/pdf"):
        assert (await client.get(f"{T}/receipts/{path}")).status_code == 409
    assert (await client.post(f"{INVOICES}/{due['id']}/cancel")).status_code == 409

    # The normal collection clears it, and it counts as money received.
    assert (await _collect(client, customer, due["id"], "100000")).status_code == 201
    assert D((await _listed(client, "customers", customer))["total_due"]) == 150000
    assert (await _collect(client, customer, due["id"], "150000")).status_code == 201
    row = await _listed(client, "customers", customer)
    assert (D(row["total_due"]), row["oldest_due_date"], D(row["opening_due"])) == (0, None, 250000)
    summary = (await client.get(f"{T}/reports/summary", params=span)).json()
    assert sum(D(m["received"]) for m in summary["collected"]) == 250000
    assert await _balance(db, tenant, "1100") == 0 == await _owed(db, tenant)
    await _check_books(db, tenant)


async def test_a_suppliers_opening_due_is_owed_but_not_bought(shop):  # noqa: F811
    client, db, tenant = shop
    supplier, day = await _supplier(client), shop_today() - timedelta(days=40)
    row = await _open(client, "suppliers", supplier, "500", as_of=day.isoformat())
    assert (D(row["total_due"]), row["oldest_due_date"]) == (500, day.isoformat())
    assert await _journals(db, tenant, "opening_due") == [{"2100": D("-500"), "3000": D("500")}]
    bought = (await client.get(f"{T}/reports/mushak-6-1", params={
        "start_date": day.isoformat(), "end_date": shop_today().isoformat()})).json()
    assert bought["lines"] == []
    assert (await client.get(f"{T}/procurement/po")).json() == []
    [po] = (await client.get(f"{T}/procurement/po", params={"with_opening": True})).json()
    assert po["is_opening"] and (po["status"], D(po["balance_due"])) == ("received", 500)

    await _pay_supplier(client, supplier, "200", po["id"])
    await _pay_supplier(client, supplier, "300")
    row = await _listed(client, "suppliers", supplier)
    assert (D(row["total_due"]), row["oldest_due_date"]) == (0, None)
    await _check_sources(db, tenant)


@pytest.mark.parametrize("kind", ["customers", "suppliers"])
async def test_an_opening_due_is_corrected_not_added(shop, kind):  # noqa: F811
    client, db, tenant = shop
    party = await (_customer if kind == "customers" else _supplier)(client, "X1")
    today, old = shop_today(), shop_today() - timedelta(days=30)
    code, sign = ("1100", 1) if kind == "customers" else ("2100", -1)
    first = {"request_id": str(uuid4()), "as_of": today.isoformat()}
    for answer in await asyncio.gather(*(_open(client, kind, party, "5000", **first) for _ in range(2))):
        assert D(answer["opening_due"]) == 5000
    await _open(client, kind, party, "50", expected=409, **first)

    # A typing mistake: 500, and it is older. The form says which amount it showed.
    await _open(client, kind, party, "500", expected=409, as_of=old.isoformat())
    await _open(client, kind, party, "500", as_of=old.isoformat(), previous="5000")
    row = await _open(client, kind, party, "5000", expected=409, **first)
    row = await _listed(client, kind, party)
    assert (D(row["opening_due"]), row["opening_as_of"], D(row["total_due"])) == (500, old.isoformat(), 500)
    by_day = await db.fetch(
        "SELECT entry_date, SUM(debit - credit) AS net FROM tenant_data.ledger_entries"
        " WHERE tenant_id = $1 AND account_code = $2 GROUP BY entry_date", tenant, code)
    assert dict(by_day) == {today: 0, old: 500 * sign}

    # Not below what was paid, not in the future; to 0 is allowed while nothing is paid.
    await _open(client, kind, party, "1", expected=422, previous="500", as_of=(today + timedelta(days=1)).isoformat())
    await _open(client, kind, party, "-1", expected=422, previous="500")
    row = await _open(client, kind, party, "0", previous="500")
    assert (D(row["opening_due"]), D(row["total_due"]), row["oldest_due_date"]) == (0, 0, None)
    await _open(client, kind, party, "300")
    if kind == "customers":
        [due] = (await client.get(INVOICES, params={"unpaid": True})).json()
        assert (await _collect(client, party, due["id"], "200")).status_code == 201
    else:
        [due] = (await client.get(f"{T}/procurement/po", params={"with_opening": True})).json()
        await _pay_supplier(client, party, "200", due["id"])
    await _open(client, kind, party, "199.99", expected=409, previous="300")
    row = await _open(client, kind, party, "200", previous="300")
    assert D(row["total_due"]) == 0
    assert await _balance(db, tenant, code) == 0
    await _check_books(db, tenant)


async def test_opening_dues_stay_in_their_shop_and_their_branch(shop):  # noqa: F811
    client, db, tenant = shop
    await _open(client, "customers", str(uuid4()), "5", expected=404)
    await _open(client, "suppliers", str(uuid4()), "5", expected=404)
    second = (await _made(client, "/branches", {"name": "Second", "code": "B2"}))["id"]
    customer = await _customer(client, "C1")
    await _open(client, "customers", customer, "100", headers={"X-Shopper-Branch": second})
    # Corrected from the main branch: the books of the second one follow.
    await _open(client, "customers", customer, "80", previous="100")
    rows = await db.fetch(
        "SELECT branch_id, SUM(debit - credit) AS net FROM tenant_data.ledger_entries"
        " WHERE tenant_id = $1 AND account_code = '1100' GROUP BY branch_id", tenant)
    assert dict(rows) == {UUID(second): 80}


async def test_an_opening_due_counts_against_the_limit(shop):  # noqa: F811
    client, _db, _tenant = shop
    product, customer = await _product(client), await _customer(client, "C1")
    await _terms(client, customer, credit_limit="150")
    await _open(client, "customers", customer, "60")
    assert (await _issue(client, await _draft(client, product, customer))).status_code == 409


# Statements.


async def test_a_customers_statement_line_by_line(shop):  # noqa: F811
    client, db, tenant = shop
    product, customer = await _product(client), await _customer(client, "C1")
    today, old = shop_today(), shop_today() - timedelta(days=30)
    await _open(client, "customers", customer, "50", as_of=old.isoformat())
    first = await _draft(client, product, customer, qty="2")
    # Written up last month, issued today: a statement of last month never changes afterwards.
    await db.execute("UPDATE tenant_data.invoices SET created_at = created_at - interval '35 days' WHERE id = $1",
                     UUID(first["id"]))
    assert (await _issue(client, first, pay="80")).status_code == 200
    await _return(client, first["id"], product, "1")
    assert (await _collect(client, customer, first["id"], "20")).status_code == 201
    sale = await _sell(client, db, {**_order(product, paid="6.64"), "customerId": customer})
    # Neither a draft nor a cancelled invoice, nor another customer's.
    await _draft(client, product, customer)
    gone = await _invoice(client, product, customer=customer)
    assert (await client.post(f"{INVOICES}/{gone['id']}/cancel")).status_code == 200
    await _invoice(client, product, customer=await _customer(client, "C2"))

    full = await _statement(client, "customers", customer)
    lines = _lines(full)
    assert lines[0] == ("opening_due", 50, 50)
    assert sorted((k, a) for k, a, _ in lines[1:]) == sorted([
        ("invoice", D(200)), ("invoice", D("96.64")), ("return", D(-100)), ("payment", D(-80)), ("payment", D(-20)),
        ("payment", D("-6.64"))])
    due = D((await _listed(client, "customers", customer))["total_due"])
    assert D(full["opening"]) == 0 and D(full["closing"]) == due == lines[-1][2] == 140
    assert (D(full["charged"]), D(full["credited"])) == (D("346.64"), D("206.64"))
    refs = {l["reference"] for l in full["lines"]}
    assert {first["invoice_no"], sale["invoice_no"]} <= refs
    assert {l["method"] for l in full["lines"] if l["kind"] == "payment"} == {"cash", "rocket"}

    # From the day after the opening due it is the balance brought forward.
    later = await _statement(client, "customers", customer, start=old + timedelta(days=1))
    assert D(later["opening"]) == 50 and D(later["closing"]) == 140 and len(later["lines"]) == 6
    before = await _statement(client, "customers", customer, end=old + timedelta(days=1))
    assert _lines(before) == [("opening_due", 50, 50)] and D(before["closing"]) == 50
    empty = await _statement(client, "customers", customer, start=old + timedelta(days=1), end=old + timedelta(days=2))
    assert empty["lines"] == [] and D(empty["opening"]) == D(empty["closing"]) == 50


async def test_money_the_shop_owes_back_is_below_zero(shop):  # noqa: F811
    client, db, tenant = shop
    product, customer, supplier = await _product(client), await _customer(client, "C1"), await _supplier(client)
    invoice = await _invoice(client, product, customer=customer)
    assert (await _pay(client, invoice["id"], "100")).status_code == 201
    await _return(client, invoice["id"], product, "1")
    assert D((await _statement(client, "customers", customer))["closing"]) == -100
    row = await _listed(client, "customers", customer)
    assert (D(row["total_due"]), row["oldest_due_date"]) == (-100, None)
    # What the shop owes a customer makes room for a new purchase.
    await _terms(client, customer, credit_allowed=False)
    assert (await _issue(client, await _draft(client, product, customer))).status_code == 200
    assert (await _refund(client, invoice["id"], "100")).status_code == 201
    assert D((await _statement(client, "customers", customer))["closing"]) == 100

    po = await _received_po(client, supplier, product)
    await _pay_supplier(client, supplier, "500", po)
    await _send_back(client, po, product, "4")
    statement = await _statement(client, "suppliers", supplier)
    assert [(k, a) for k, a, _ in _lines(statement)][0] == ("purchase", 500)
    assert D(statement["closing"]) == -200 == D((await _listed(client, "suppliers", supplier))["total_due"])
    await _check_sources(db, tenant)


async def test_statements_equal_what_is_owed_after_a_mixed_run(shop):  # noqa: F811
    """Old unlinked collections, advances, uneven returns: every closing is the due of the list, and of the books."""
    client, db, tenant = shop
    product = await _product(client)
    customers = [await _customer(client, f"C{n}") for n in range(2)]
    suppliers = [await _supplier(client, f"S{n}") for n in range(2)]
    for n, customer in enumerate(customers):
        await _open(client, "customers", customer, f"{70 + n}.35")
        for qty in ("1", "3"):
            invoice = await _invoice(client, product, qty=qty, customer=customer)
            assert (await _pay(client, invoice["id"], "33.33", payment_method="nagad")).status_code == 201
            await _return(client, invoice["id"], product, "1")
        sale = await _sell(client, db, _order(product, qty=2, paid="50"))
        assert (await _collect(client, customer, sale["id"], "25.50")).status_code == 201
    old = await db.fetchval(
        "INSERT INTO tenant_data.customer_collections (tenant_id, customer_id, amount, payment_method)"
        " VALUES ($1, $2, 40, 'cash') RETURNING id", tenant, UUID(customers[0]))
    due = (await client.get(INVOICES, params={"customer_id": customers[0], "unpaid": True})).json()[0]
    applied = await client.post(f"{COLLECTIONS}/{old}/apply", json={
        "invoice_id": due["id"], "amount": "15", "request_id": str(uuid4())})
    assert applied.status_code == 200, applied.text

    for n, supplier in enumerate(suppliers):
        await _open(client, "suppliers", supplier, f"{90 + n}.10")
        po = await _made(client, "/procurement/po", {"supplier_id": supplier, "po_no": f"P{n}", "lines": [
            {"product_id": product, "qty": "7", "unit_cost": "33.3333"}]})
        await _made(client, f"/procurement/po/{po['id']}/receive", {})
        await _send_back(client, po["id"], product, "2")
        await _pay_supplier(client, supplier, "60", po["id"])
        await _pay_supplier(client, supplier, "400", is_advance=True)

    for kind, parties, total in (
        ("customers", customers, await _owed(db, tenant)), ("suppliers", suppliers, -await _balance(db, tenant, "2100"))):
        closings = [D((await _statement(client, kind, p))["closing"]) for p in parties]
        assert closings == [D((await _listed(client, kind, p))["total_due"]) for p in parties]
        assert sum(closings) == total
    await _check_sources(db, tenant)


async def test_the_oldest_due_date_skips_what_is_paid(shop):  # noqa: F811
    client, db, tenant = shop
    product, customer, supplier = await _product(client), await _customer(client, "C1"), await _supplier(client)
    days = [shop_today() - timedelta(days=n) for n in (30, 10)]
    for party, kind in ((customer, "customers"), (supplier, "suppliers")):
        await _open(client, kind, party, "100", as_of=days[0].isoformat())
    invoice = await _invoice(client, product, customer=customer)
    po = await _received_po(client, supplier, product)
    for table, entry in (("invoices", invoice["id"]), ("purchase_orders", po)):
        await db.execute(f"UPDATE tenant_data.{table} SET created_at = $2::date WHERE id = $1", UUID(entry), days[1])
        await db.execute("UPDATE tenant_data.ledger_entries SET entry_date = $2 WHERE reference_id = $1", UUID(entry), days[1])

    async def oldest():
        return [(await _listed(client, kind, p))["oldest_due_date"]
                for kind, p in (("customers", customer), ("suppliers", supplier))]

    assert await oldest() == [days[0].isoformat()] * 2
    # Money without an invoice or order pays the oldest first.
    await _pay_supplier(client, supplier, "100")
    await db.execute("INSERT INTO tenant_data.customer_collections (tenant_id, customer_id, amount, payment_method)"
                     " VALUES ($1, $2, 100, 'cash')", tenant, UUID(customer))
    assert await oldest() == [days[1].isoformat()] * 2


async def test_statement_as_pdf_in_both_languages_and_who_may_read_it(shop):  # noqa: F811
    client, _db, _tenant = shop
    customer, supplier = await _customer(client, "C1"), await _supplier(client)
    await _open(client, "customers", customer, "50")
    _id, _name, cashier = await _staff(client, "cashier")
    for kind, party in (("customers", customer), ("suppliers", supplier)):
        for lang in ("en", "bn"):
            got = await _statement(client, kind, party, format="pdf", lang=lang)
            assert got.headers["content-type"] == "application/pdf" and got.content.startswith(b"%PDF")
        path, days = f"{T}/{kind}/{party}/statement", {"date_from": "2026-01-01", "date_to": "2026-12-31"}
        seen = await client.get(path, params=days, headers=cashier)
        assert seen.status_code == (200 if kind == "customers" else 403)
        assert (await client.get(path, params={**days, "date_to": "2027-01-02"})).status_code == 422
        assert (await client.get(path, params={**days, "date_to": "2025-12-31"})).status_code == 422
        assert (await client.get(f"{T}/{kind}/{uuid4()}/statement", params=days)).status_code == 404


async def test_payment_terms_of_a_supplier(shop):  # noqa: F811
    client, _db, _tenant = shop
    supplier = await _supplier(client)
    path = f"{T}/suppliers/{supplier}"
    assert (await _listed(client, "suppliers", supplier))["payment_terms_days"] is None
    for sent, kept in ((30, 30), ({}, 30), (None, None)):
        body = {"name_en": "S"} if sent == {} else {"payment_terms_days": sent}
        assert (await client.patch(path, json=body)).json()["payment_terms_days"] == kept
    assert (await client.patch(path, json={"payment_terms_days": -1})).status_code == 422
