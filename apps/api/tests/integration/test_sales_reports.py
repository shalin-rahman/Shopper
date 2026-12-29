"""U9: sales by product, category, brand, cashier, branch and method, and dues by age, on the scratch DB."""

from __future__ import annotations

import io
import os
from datetime import timedelta
from decimal import Decimal
from uuid import uuid4

import asyncpg
import openpyxl
import pytest

from core.clock import shop_now, shop_today
from tests.integration.test_invoice_money import _customer, _pay
from tests.integration.test_reports_and_admin import (
    BY_DAY, INVOICES, _client, _create_and_issue_invoice, _create_product, _give_back, _login, _sale, _seeded_app,
    live_settings,  # noqa: F401
)
from tests.integration.test_sale_integrity import _order

pytestmark = pytest.mark.skipif(
    not (os.getenv("INTEGRATION_TEST") == "1" and os.getenv("MIGRATE_DATABASE_URL") and os.getenv("DATABASE_URL")),
    reason="Set INTEGRATION_TEST=1, MIGRATE_DATABASE_URL and DATABASE_URL to run sales report integration tests",
)

SALES = "/v1/tenant/reports/sales"
AGES = "/v1/tenant/reports/due-ages"
D = Decimal


async def _custom_sale(client, price, headers, **extra) -> str:
    made = await client.post(INVOICES, headers=headers, json={
        "invoice_no": f"C-{uuid4().hex[:8]}",
        "lines": [{"description": "Delivery", "qty": "1", "unit_price": price}], **extra})
    assert made.status_code == 201, made.text
    issued = await client.post(f"{INVOICES}/{made.json()['id']}/issue", headers=headers)
    assert issued.status_code == 200, issued.text
    return made.json()["id"]


async def _account_4000(db, tenant, start, end) -> Decimal:
    return await db.fetchval(
        "SELECT COALESCE(SUM(credit - debit), 0) FROM tenant_data.ledger_entries"
        " WHERE tenant_id = $1 AND account_code = '4000' AND entry_date BETWEEN $2 AND $3", tenant, start, end)


@pytest.mark.asyncio
async def test_sales_reports_equal_a_hand_worked_example_and_the_books(live_settings):  # noqa: F811
    async with _seeded_app() as (app, shops, dsn), _client(app, shops[0]["subdomain"]) as client:
        client.headers.update(await _login(client, shops[0]["username"], shops[0]["password"]))
        tenant = shops[0]["tenant_id"]
        today = shop_today()
        before = today - timedelta(days=2)
        a = await _create_product(client, {}, stock=20)
        b = await _create_product(client, {}, stock=20)
        second = await client.post("/v1/tenant/branches", json={"name": "Second", "code": "B2"})
        assert second.status_code == 201, second.text
        second = second.json()["id"]
        c1, c2, c3 = [await _customer(client, code) for code in ("C1", "C2", "C3")]

        # A: 4 x 100 less 40 = 360, 200 paid in cash, one brought back (90).
        first = await _sale(client, a, qty="4", discount="40", customer_id=c1)
        assert (await _pay(client, first["id"], "200")).status_code == 201
        await _give_back(client, first, a)
        # B: 2 x 100 and 30 VAT, paid by bKash.
        taxed = await _create_and_issue_invoice(client, {}, b, qty=2)
        assert (await _pay(client, taxed["id"], "230", payment_method="bkash")).status_code == 201
        # Cancelled the same day.
        gone = await _sale(client, a)
        assert (await client.post(f"{INVOICES}/{gone['id']}/cancel")).status_code == 200
        # No product, on credit, at the second branch.
        custom = await _custom_sale(client, "50", {"X-Shopper-Branch": second}, customer_id=c1)
        # Sold on the till two days ago on credit (89.90 and 6.74 VAT), cancelled today.
        late = {**_order(a, paid="0"), "createdAt": (shop_now() - timedelta(days=2)).isoformat()}
        punch = await client.post("/v1/tenant/pos/offline-punch", json=[late])
        assert punch.json()["rejected"] == [], punch.text
        (till,) = (await client.get(INVOICES, params={"q": late["orderNumber"]})).json()
        cancelled = await client.post(f"{INVOICES}/{till['id']}/cancel")
        assert cancelled.status_code == 200, cancelled.text
        # Opening dues are owed but were never sales.
        for customer, amount, age in ((c2, "500", 100), (c3, "200", 45)):
            opened = await client.post(f"/v1/tenant/customers/{customer}/opening-due", json={
                "amount": amount, "as_of": str(today - timedelta(days=age)), "request_id": str(uuid4())})
            assert opened.status_code == 200, opened.text

        db = await asyncpg.connect(dsn)
        try:
            category = str(await db.fetchval(
                "INSERT INTO tenant_data.product_categories (tenant_id, name_en, name_bn, slug)"
                " VALUES ($1, 'Grocery', 'মুদি', 'grocery') RETURNING id", tenant))
            await db.execute(
                "UPDATE tenant_data.products SET category_id = $1::uuid, brand = 'Acme' WHERE id = $2::uuid",
                category, a)
            await db.execute("UPDATE tenant_data.invoices SET created_by = NULL WHERE id = $1::uuid", custom)
            books_today = await _account_4000(db, tenant, today, today)
            books_before = await _account_4000(db, tenant, before, before)
        finally:
            await db.close()
        assert (books_today, books_before) == (D("430.10"), D("89.90"))

        async def report(by, start=today, end=today, **more):
            got = await client.get(SALES, params={"by": by, "date_from": str(start), "date_to": str(end), **more})
            assert got.status_code == 200, got.text
            body = got.json()
            rows = {
                row["key"]: tuple(
                    None if row[name] is None else D(row[name])
                    for name in ("quantity", "net_sales", "vat", "cost", "profit", "returns"))
                for row in body["rows"]}
            return body, rows

        total = (D("430.10"), D("23.26"), D(240), D("190.10"), D(90))
        for by in ("product", "category", "brand", "cashier", "branch", "method"):
            body, rows = await report(by)
            assert tuple(D(body["totals"][n]) for n in ("net_sales", "vat", "cost", "profit", "returns")) == total, by
            assert sum(r[1] for r in rows.values()) == books_today, by
            body, _ = await report(by, before, before)
            assert D(body["totals"]["net_sales"]) == books_before, by

        _, rows = await report("product")
        assert rows == {
            a: (2, D("180.10"), D("-6.74"), 120, D("60.10"), 90),
            b: (2, 200, 30, 120, 80, 0),
            None: (1, 50, 0, 0, 50, 0),
        }
        _, rows = await report("category")
        assert {k: r[1] for k, r in rows.items()} == {category: D("180.10"), None: 250}
        _, rows = await report("brand")
        assert {k: r[1] for k, r in rows.items()} == {"Acme": D("180.10"), None: 250}
        body, rows = await report("cashier")
        assert rows[None][1] == 50 and len(rows) == 2
        _, rows = await report("branch")
        assert sorted(r[1] for r in rows.values()) == [50, D("380.10")] and rows[second][1] == 50
        # Money paid at the counter; the return comes off cash and due in the sale's own shares.
        _, rows = await report("method")
        assert {k: (r[1], r[3]) for k, r in rows.items()} == {
            "cash": (150, 100), "bkash": (200, 120), "due": (D("80.10"), 20)}
        assert all(r[0] is None for r in rows.values())

        body, rows = await report("product", branch_id=second)
        assert (D(body["totals"]["net_sales"]), list(rows)) == (50, [None])

        got = await client.get(SALES, params={
            "by": "product", "date_from": str(today), "date_to": str(today), "format": "xlsx"})
        sheet = list(openpyxl.load_workbook(io.BytesIO(got.content)).active.values)
        assert len(sheet) == 5 and sheet[-1][0] == "Total"
        assert D(str(sheet[-1][sheet[0].index("Net sales")])) == books_today

        by_day = (await client.get(BY_DAY, params={"date_from": str(before), "date_to": str(today)})).json()
        assert [tuple(D(day[n]) for n in ("net_sales", "cost", "profit")) for day in by_day["days"]] == [
            (D("89.90"), 60, D("29.90")), (0, 0, 0), (D("430.10"), 240, D("190.10"))]
        assert D(by_day["totals"]["net_sales"]) == books_today + books_before
        there = (await client.get(BY_DAY, params={
            "date_from": str(today), "date_to": str(today), "branch_id": second})).json()["totals"]
        assert (there["sales_count"], D(there["net_total"]), D(there["net_sales"]), D(there["received"])) == (
            1, 50, 50, 0)

        for params in ({"by": "nonsense"}, {"by": "product", "date_to": str(before)}):
            refused = await client.get(
                SALES, params={"date_from": str(today), "date_to": str(today), **params})
            assert refused.status_code == 422, refused.text

        # Money not on a bill pays the oldest first: C1 owes 70 and 50, C2 and C3 their opening dues.
        ages = (await client.get(AGES)).json()
        buckets = ("d0_30", "d31_60", "d61_90", "d90_plus", "total")
        assert {r["customer_id"]: tuple(D(r[n]) for n in buckets) for r in ages["rows"]} == {
            c1: (120, 0, 0, 0, 120), c2: (0, 0, 0, 500, 500), c3: (0, 200, 0, 0, 200)}
        assert tuple(D(ages["totals"][n]) for n in buckets) == (120, 200, 0, 500, 820)
        there = (await client.get(AGES, params={"branch_id": second})).json()
        assert [(r["customer_id"], D(r["total"])) for r in there["rows"]] == [(c1, 50)]
        got = await client.get(AGES, params={"format": "xlsx"})
        sheet = list(openpyxl.load_workbook(io.BytesIO(got.content)).active.values)
        assert len(sheet) == 5 and D(str(sheet[-1][-1])) == 820


@pytest.mark.asyncio
async def test_shares_that_do_not_divide_still_add_up(live_settings):  # noqa: F811
    async with _seeded_app() as (app, shops, _), _client(app, shops[0]["subdomain"]) as client:
        client.headers.update(await _login(client, shops[0]["username"], shops[0]["password"]))
        product = await _create_product(client, {}, stock=5)
        sold = await _sale(client, product, discount="30", customer_id=await _customer(client, "C1"))
        for method in ("cash", "bkash"):
            assert (await _pay(client, sold["id"], "10", payment_method=method)).status_code == 201

        today = str(shop_today())
        got = await client.get(SALES, params={"by": "method", "date_from": today, "date_to": today})
        assert got.status_code == 200, got.text
        # A cost of 60 over 10, 10 and 50 of 70.
        assert {r["key"]: D(r["cost"]) for r in got.json()["rows"]} == {
            "bkash": D("8.5714"), "cash": D("8.5715"), "due": D("42.8571")}
        assert D(got.json()["totals"]["cost"]) == 60
