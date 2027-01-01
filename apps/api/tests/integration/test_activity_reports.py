"""U14: purchase, expense, stock and collection reports, and Excel and PDF files of every report."""
import io
import os
import zipfile
from decimal import Decimal
from uuid import UUID, uuid4

import openpyxl
import pytest

from core.clock import shop_today
from tests.integration.test_books import _expense, _mixed_run
from tests.integration.seed import drop_tenant, seed_demo
from tests.integration.test_invoice_money import _customer, _invoice
from tests.integration.test_pos_e2e import _migrate_dsn, live_settings  # noqa: F401
from tests.integration.test_repeated_requests import _category, _made, _received_po, _supplier
from tests.integration.test_sale_integrity import _product, shop  # noqa: F401
from tests.integration.test_staff_access import _staff

pytestmark = pytest.mark.skipif(
    not (
        os.getenv("INTEGRATION_TEST") == "1"
        and os.getenv("MIGRATE_DATABASE_URL")
        and os.getenv("DATABASE_URL")
    ),
    reason="Set INTEGRATION_TEST=1, MIGRATE_DATABASE_URL and DATABASE_URL to run the report checks",
)

R = "/v1/tenant/reports"
D = Decimal
NEW = ("purchases", "expenses", "stock-movements", "stock-losses", "collections")


async def _get(client, report, expected=200, days=7, **params):
    today = shop_today()
    got = await client.get(f"{R}/{report}", params={
        "date_from": str(today.fromordinal(today.toordinal() - days)), "date_to": str(today), **params})
    assert got.status_code == expected, f"{report} {params}: {got.text[:500]}"
    return got if params.get("format") in ("xlsx", "pdf") else got.json()


def _sheet(got):
    return list(openpyxl.load_workbook(io.BytesIO(got.content)).active.iter_rows(values_only=True))


async def _ledger(db, tenant, account, side, *ref_types):
    return await db.fetchval(
        f"SELECT COALESCE(SUM({side}), 0) FROM tenant_data.ledger_entries"
        " WHERE tenant_id = $1 AND account_code = $2 AND reference_type = ANY($3::text[])",
        tenant, account, list(ref_types))


async def test_the_totals_are_those_of_the_books(shop):  # noqa: F811
    client, db, tenant = shop
    await _mixed_run(client, db, tenant)

    bought = await _get(client, "purchases")
    assert D(bought["totals"]["value"]) == await _ledger(db, tenant, "1200", "debit", "purchase") > 0
    assert D(bought["totals"]["returns"]) == await _ledger(db, tenant, "1200", "credit", "purchase_return") > 0
    assert D(bought["totals"]["net"]) == D(bought["totals"]["value"]) - D(bought["totals"]["returns"])
    for by in ("supplier", "product", "category"):
        assert (await _get(client, "purchases", by=by))["totals"]["net"] == bought["totals"]["net"]

    spent = await _get(client, "expenses")
    books = await _ledger(db, tenant, "5001", "debit - credit", "expense")
    assert D(spent["totals"]["amount"]) == books > 0
    for by in ("day", "category", "branch", "method"):
        report = await _get(client, "expenses", by=by)
        assert sum(D(g["amount"]) for g in report["groups"]) == books

    lost = await _get(client, "stock-losses")
    # A paid receipt also leaves its paisa rounding in 5002: that is not a movement lost.
    net = await db.fetchval(
        "SELECT COALESCE(SUM(l.debit - l.credit), 0) FROM tenant_data.ledger_entries l"
        " JOIN tenant_data.stock_transactions st ON st.id = l.reference_id"
        " WHERE l.tenant_id = $1 AND l.account_code = '5002' AND st.transaction_type <> 'in'", tenant)
    assert D(lost["totals"]["cost"]) == net + D(lost["received_free"]["cost"]) > 0
    assert sum(D(r["cost"]) for r in lost["rows"]) == D(lost["totals"]["cost"])

    stock = await _get(client, "stock-movements")
    held = await db.fetchval(
        "SELECT SUM(l.quantity) FROM tenant_data.stock_levels l WHERE l.tenant_id = $1", tenant)
    assert D(stock["totals"]["closing"]) == held
    for row in stock["rows"]:
        assert D(row["closing"]) == D(row["opening"]) + D(row["in"]) - D(row["out"])

    money = await _get(client, "collections")
    assert D(money["totals"]["paid"]) == await db.fetchval(
        "SELECT SUM(amount) FROM tenant_data.supplier_payments WHERE tenant_id = $1 AND voided_at IS NULL", tenant)


async def test_the_three_stock_values_are_equal(shop):  # noqa: F811
    client, db, tenant = shop
    await _mixed_run(client, db, tenant)

    value = await db.fetchval(
        "SELECT SUM(quantity_remaining * unit_cost) FROM tenant_data.cost_layers WHERE tenant_id = $1", tenant)
    home = await _get(client, "summary")
    valuation = (await client.get(f"{R}/stock-valuation")).json()
    assert D(home["stock_value"]) == D(valuation["total_inventory_value"]) == value.quantize(D("0.01"))


async def test_aging_goes_by_cost_layer_and_leaves_out_empty_products(shop):  # noqa: F811
    client, db, tenant = shop
    product = await _product(client)
    empty = await _product(client, "EMPTY")
    await _made(client, "/inventory/adjust", {"sku": "EMPTY", "qty": "1000", "type": "damage"})
    await db.execute(
        "UPDATE tenant_data.cost_layers SET created_at = created_at - interval '100 days' WHERE product_id = $1", product)
    await _made(client, "/inventory/receive", {"sku": "A", "qty": "4", "unit_cost": "50", "type": "in"})

    aging = (await client.get(f"{R}/inventory-aging")).json()
    assert empty and [i["sku"] for i in aging["items"]] == ["A"]
    item = aging["items"][0]
    assert (D(item["qty_0_30"]), D(item["qty_90_plus"])) == (4, 1000)
    assert item["days_since_sale"] is None


async def test_more_than_100_movements_page_without_a_repeat_or_a_gap(shop):  # noqa: F811
    client, _db, _tenant = shop
    await _product(client)
    for _ in range(120):
        await _made(client, "/inventory/adjust", {"sku": "A", "qty": "1", "type": "expired"})

    pages = [await _get(client, "stock-movements", view="lines", reason="expired", page=page) for page in (1, 2, 3)]
    assert [len(p["rows"]) for p in pages] == [50, 50, 20] and pages[0]["count"] == 120
    assert len({row["id"] for page in pages for row in page["rows"]}) == 120
    assert D((await _get(client, "stock-losses"))["totals"]["qty"]) == 120

    staff = pages[0]["staff"][0]["id"]
    assert (await _get(client, "stock-movements", staff_id=staff, sku="A"))["count"] == 121  # and the opening stock
    assert (await _get(client, "stock-movements", staff_id=str(uuid4())))["count"] == 0


@pytest.mark.parametrize("lang", ["en", "bn"])
async def test_every_report_makes_both_files(shop, lang):  # noqa: F811
    client, db, tenant = shop
    await _mixed_run(client, db, tenant)

    old = ("sales-by-day", "sales", "due-ages", "inventory-aging", "stock-valuation", "vat-register",
           "business-analytics", "mushak-6-10", "mushak-6-1")
    books = ("../books/trial-balance", "../books/profit-loss", "../books/balance-sheet", "../books/ledger")
    today = shop_today()
    for report in NEW + old + books:
        for kind in ("xlsx", "pdf"):
            got = await _get(client, report, format=kind, lang=lang, month=today.month, year=today.year)
            if kind == "pdf":
                assert got.content.startswith(b"%PDF"), report
            else:
                assert zipfile.is_zipfile(io.BytesIO(got.content)) and _sheet(got), report


async def test_a_file_holds_the_total_of_the_json_and_names_stay_text(shop):  # noqa: F811
    client, db, tenant = shop
    customer = await _customer(client, "=1+1")
    await db.execute("UPDATE tenant_data.customers SET name_en = '=1+1' WHERE id = $1", customer)
    supplier = await _supplier(client)
    await db.execute("UPDATE tenant_data.suppliers SET name_en = '=1+1' WHERE tenant_id = $1", tenant)
    await _received_po(client, supplier, await _product(client))

    bought = await _get(client, "purchases", by="supplier")
    got = await _get(client, "purchases", by="supplier", format="xlsx")
    rows = _sheet(got)
    total = next(row for row in rows if row[0] == "Total")
    assert D(str(total[-1])) == D(bought["totals"]["net"]) == 500
    cells = [cell for row in openpyxl.load_workbook(io.BytesIO(got.content)).active.iter_rows() for cell in row]
    named = [cell for cell in cells if cell.value == "=1+1"]
    assert named and all(cell.data_type == "s" for cell in named)


async def test_salaries_are_one_line_for_a_manager(shop):  # noqa: F811
    client, db, tenant = shop
    staff = await db.fetchval("SELECT id FROM tenant_data.staff WHERE tenant_id = $1 LIMIT 1", tenant)
    category = await _category(db, tenant, "Salary")
    await _expense(client, category, "700")
    await db.execute(
        "UPDATE tenant_data.expenses SET paid_staff_id = $1, pay_month = date_trunc('month', now())::date, pay_kind = 'salary', description = 'Karim' WHERE tenant_id = $2", staff, tenant)
    assert "Karim" in str((await _get(client, "expenses"))["rows"])

    await _made(client, "/staff", {"username": "boss", "password": "password-123", "full_name": "B", "role": "manager"})
    login = await client.post("/v1/tenant/auth/login", json={"username": "boss", "password": "password-123"})
    client.headers["Authorization"] = f"Bearer {login.json()['access_token']}"
    report = await _get(client, "expenses")
    assert "Karim" not in str(report) and D(report["totals"]["amount"]) == 700
    assert [row["description"] for row in report["rows"]] == ["Salary"]
    by_method = await _get(client, "expenses", by="method")
    assert [group["label"] for group in by_method["groups"]] == ["cash"]


async def test_not_received_leaves_out_drafts_and_is_shop_wide(shop):  # noqa: F811
    client, db, tenant = shop
    product = await _product(client)
    supplier = await _supplier(client)
    order = await _made(client, "/procurement/po", {"supplier_id": supplier, "po_no": "NR-1", "lines": [
        {"product_id": product, "qty": "2", "unit_cost": "50"}]})
    assert D((await _get(client, "purchases"))["totals"]["not_received"]) == 0

    await db.execute("UPDATE tenant_data.purchase_orders SET status = 'sent' WHERE id = $1::text::uuid", order["id"])
    assert D((await _get(client, "purchases"))["totals"]["not_received"]) == 100

    branch = await db.fetchval("SELECT id FROM tenant_data.branches WHERE tenant_id = $1 LIMIT 1", tenant)
    assert "not_received" not in (await _get(client, "purchases", branch_id=str(branch)))["totals"]


async def test_the_cash_book_names_the_invoice_and_the_person(shop):  # noqa: F811
    client, _db, _tenant = shop
    customer = await _customer(client, "RAHIM")
    sold = await _made(client, "/invoices", {"invoice_no": "CB-1", "customer_id": customer, "lines": [
        {"product_id": await _product(client), "description": "A", "qty": "1", "unit_price": "100"}]})
    assert (await client.post(f"/v1/tenant/invoices/{sold['id']}/issue")).status_code == 200
    taken = await client.post("/v1/tenant/customers/collections", json={
        "customer_id": customer, "invoice_id": sold["id"], "amount": "40", "payment_method": "cash",
        "request_id": str(uuid4())})
    assert taken.status_code == 201, taken.text

    lines = (await _get(client, "../books/ledger"))["lines"]
    paid = next(line for line in lines if line["reference_type"] in ("payment", "collection"))
    assert paid["document_no"] == "CB-1" and paid["party"] == "RAHIM"


async def test_who_may_read_and_whose_rows_show(shop):  # noqa: F811
    client, db, tenant = shop
    await _mixed_run(client, db, tenant)
    for report in NEW:
        await _get(client, report, expected=422, days=367)
        await _get(client, report, expected=404, branch_id=str(uuid4()))

    mine = client.headers["Authorization"]
    await _made(client, "/staff", {"username": "till", "password": "password-123", "full_name": "T", "role": "cashier"})
    login = await client.post("/v1/tenant/auth/login", json={"username": "till", "password": "password-123"})
    client.headers["Authorization"] = f"Bearer {login.json()['access_token']}"
    for report in NEW:
        await _get(client, report, expected=403)
    client.headers["Authorization"] = mine

    other = await seed_demo(_migrate_dsn())
    try:
        login = await client.post(
            f"http://{other['subdomain']}.localhost/v1/tenant/auth/login",
            json={"username": other["username"], "password": other["password"]})
        client.base_url = f"http://{other['subdomain']}.localhost"
        client.headers["Authorization"] = f"Bearer {login.json()['access_token']}"
        for report in NEW:
            assert (await _get(client, report))["count"] == 0, report
    finally:
        await drop_tenant(_migrate_dsn(), other["tenant_id"])


async def test_the_shop_chooses_sales_before_or_after_returns(shop):  # noqa: F811
    client, _, _ = shop
    product = await _product(client)
    invoice = await _invoice(client, product, qty="3")
    line = (await _get_invoice(client, invoice["id"]))["lines"][0]
    returned = await client.post("/v1/tenant/invoices/returns", json={
        "invoice_id": invoice["id"], "reason": "x", "request_id": str(uuid4()),
        "items": [{"invoice_line_id": line["id"], "product_id": product, "qty": "1"}]})
    assert returned.status_code == 201, returned.text

    url = "/v1/tenant/settings"
    for role in ("manager", "cashier"):
        _, _, headers = await _staff(client, role)
        refused = await client.patch(url, json={"sales_after_returns": True}, headers=headers)
        assert refused.status_code == 403, role

    for after, sales in ((False, 300), (True, 200)):
        if after:
            saved = await client.patch(url, json={"sales_after_returns": True})
            assert saved.status_code == 200, saved.text
        assert (await client.get(url)).json()["sales_after_returns"] is after

        summary = await _get(client, "summary")
        by_day = await _get(client, "sales-by-day")
        grouped = await _get(client, "sales")
        for got in (summary, by_day, grouped):
            assert got["after_returns"] is after
        assert D(summary["sales_total"]) == D(by_day["totals"]["sales_total"]) == sales
        assert D(summary["returns_total"]) == 100
        # Net sales stays the books' figure; before returns, the sales beside it include what came back.
        assert D(grouped["totals"]["net_sales"]) == 200
        assert D(grouped["totals"]["sales"]) == (200 if after else 300)

        words = "(after returns)" if after else "(before returns)"
        for report, header in (("sales-by-day", "Sold"), ("sales", f"Sales {words[1:-1]}")):
            got = await _get(client, report, format="xlsx")
            cells = [str(c) for row in _sheet(got) for c in row if c]
            # The title is on the second sheet, with the shop and the period.
            about = openpyxl.load_workbook(io.BytesIO(got.content))["Report"]
            assert any(words in str(c) for row in about.iter_rows(values_only=True) for c in row), report
            assert header in cells, (report, cells)
            if report == "sales-by-day":
                assert ("Net" in cells) is not after


async def test_an_edited_invoice_and_the_old_one_link_to_each_other(shop):  # noqa: F811
    client, db, _ = shop
    product = await _product(client)
    old = await _invoice(client, product)
    edited = await client.post(f"/v1/tenant/invoices/{old['id']}/replace", json={
        "invoice_no": "E-1", "reason": "Wrong price", "request_id": str(uuid4()),
        "lines": [{"product_id": product, "description": "A", "qty": "1", "unit_price": "90"}]})
    assert edited.status_code == 201, edited.text
    new = edited.json()
    assert new["replaces_no"] == old["invoice_no"]

    seen = await _get_invoice(client, old["id"])
    assert (seen["replaced_by_id"], seen["replaced_by_no"]) == (new["id"], "E-1")
    assert (await _get_invoice(client, new["id"]))["replaces_no"] == old["invoice_no"]
    listed = {row["id"]: row for row in (await client.get("/v1/tenant/invoices?limit=50")).json()}
    assert listed[old["id"]]["replaced_by_no"] == "E-1"
    assert listed[new["id"]]["replaces_no"] == old["invoice_no"]

    # Another shop's invoice naming this one as replaced is never shown.
    other = await seed_demo(_migrate_dsn())
    try:
        alone = await _invoice(client, product)
        await db.execute(
            "INSERT INTO tenant_data.invoices (tenant_id, invoice_no, replaces_id) VALUES ($1, 'OTHER-1', $2::uuid)",
            UUID(str(other["tenant_id"])), alone["id"])
        assert (await _get_invoice(client, alone["id"]))["replaced_by_no"] is None
    finally:
        await drop_tenant(_migrate_dsn(), other["tenant_id"])


async def _get_invoice(client, invoice):
    got = await client.get(f"/v1/tenant/invoices/{invoice}")
    assert got.status_code == 200, got.text
    return got.json()
