"""Who may do what: every row of the role table, for every role, on the real routes.

The table is session S7 of the master plan. A new write route belongs in ROWS or in EXCEPTIONS.
"""

from __future__ import annotations

import os
from decimal import Decimal
from uuid import UUID, uuid4

import pytest

from tests.integration.test_invoice_money import _customer, _invoice, _pay
from tests.integration.test_pos_e2e import live_settings  # noqa: F401
from tests.integration.test_sale_integrity import _order, _product, shop  # noqa: F401
from tests.integration.test_staff_access import _change, _staff

needs_db = pytest.mark.skipif(
    not (
        os.getenv("INTEGRATION_TEST") == "1"
        and os.getenv("MIGRATE_DATABASE_URL")
        and os.getenv("DATABASE_URL")
    ),
    reason="Set INTEGRATION_TEST=1, MIGRATE_DATABASE_URL and DATABASE_URL to run the role checks",
)

T = "/v1/tenant"
ROLES = ("cashier", "accountant", "manager", "admin")
EVERYONE, OFFICE, MANAGERS = ROLES, ROLES[1:], ROLES[2:]


def _money(**extra):
    return {"amount": "100", "payment_method": "cash", "request_id": str(uuid4()), **extra}


def _opening(_f):
    return {"amount": "10", "request_id": str(uuid4())}


def _lines(f):
    return [{"product_id": f["product"], "description": "A", "qty": "1", "unit_price": "100"}]


# Row: (roles that may, [(method, route, ids for the route, body, answer when allowed)]).
# Ids and bodies name things made by _things(). The calls of a row run in order.
ROWS = {
    "sell, take payment, return, refund, cancel a draft": (EVERYONE, [
        ("GET", f"{T}/pos/sync", {}, None, 200),
        ("POST", f"{T}/pos/offline-punch", {}, lambda f: [_order(f["product"])], 200),
        ("POST", f"{T}/invoices", {}, lambda f: {"invoice_no": uuid4().hex[:12], "lines": _lines(f)}, 201),
        ("GET", f"{T}/invoices", {}, None, 200),
        ("POST", f"{T}/invoices/{{id}}/issue", {"id": "draft"}, None, 200),
        ("POST", f"{T}/invoices/{{id}}/payments", {"id": "draft"}, lambda f: _money(), 201),
        ("POST", f"{T}/invoices/returns", {}, lambda f: {
            "invoice_id": f["draft"], "reason": "x", "items": [{"product_id": f["product"], "qty": "1"}]}, 201),
        ("POST", f"{T}/invoices/{{id}}/refunds", {"id": "draft"}, lambda f: _money(), 201),
        ("POST", f"{T}/customers/collections", {}, lambda f: _money(
            customer_id=f["customer"], invoice_id=f["due"]), 201),
        ("POST", f"{T}/invoices/{{id}}/cancel", {"id": "other_draft"}, None, 200),
    ]),
    "customers and expenses": (EVERYONE, [
        ("GET", f"{T}/customers", {}, None, 200),
        ("POST", f"{T}/customers", {}, lambda f: {"code": "C2", "name_en": "C2"}, 201),
        ("PATCH", f"{T}/customers/{{customer_id}}", {"customer_id": "customer"}, lambda f: {"name_en": "New"}, 200),
        ("GET", f"{T}/expenses", {}, None, 200),
        ("GET", f"{T}/expenses/categories", {}, None, 200),
        ("POST", f"{T}/expenses", {}, lambda f: {"category_id": f["expense_category"], "amount": "10"}, 201),
    ]),
    "expense templates": (EVERYONE, [
        ("GET", f"{T}/expenses/templates", {}, None, 200),
        ("GET", f"{T}/expenses/templates/due", {}, None, 200),
        ("POST", f"{T}/expenses/templates/{{template_id}}/record", {"template_id": "template"}, lambda f: {}, 201),
    ]),
    "set up expense templates": (MANAGERS, [
        ("POST", f"{T}/expenses/templates", {},
         lambda f: {"category_id": f["expense_category"], "amount": "5", "day_of_month": 1}, 201),
        ("PUT", f"{T}/expenses/templates/{{template_id}}", {"template_id": "template"},
         lambda f: {"category_id": f["expense_category"], "amount": "6", "day_of_month": 2}, 200),
    ]),
    "cash shift": (EVERYONE, [
        ("POST", f"{T}/shifts", {}, lambda f: {"opening_cash": "0"}, 200),
        ("GET", f"{T}/shifts/current", {}, None, 200),
        ("GET", f"{T}/shifts", {}, None, 200),
    ]),
    "day-end report": (OFFICE, [("GET", f"{T}/shifts/day-end", {}, None, 200)]),
    "customer statement": (EVERYONE, [
        ("GET", f"{T}/customers/{{customer_id}}/statement?date_from=2026-12-01&date_to=2026-12-31",
         {"customer_id": "customer"}, None, 200),
    ]),
    "supplier statement": (OFFICE, [
        ("GET", f"{T}/suppliers/{{supplier_id}}/statement?date_from=2026-12-01&date_to=2026-12-31",
         {"supplier_id": "supplier"}, None, 200),
    ]),
    "opening dues": (MANAGERS, [
        ("POST", f"{T}/customers/{{customer_id}}/opening-due", {"customer_id": "customer"}, _opening, 200),
        ("POST", f"{T}/suppliers/{{supplier_id}}/opening-due", {"supplier_id": "supplier"}, _opening, 200),
    ]),
    "products: list and labels": (EVERYONE, [
        ("GET", f"{T}/products", {}, None, 200),
        ("GET", f"{T}/products/{{product_id}}", {"product_id": "product"}, None, 200),
        ("GET", f"{T}/products/categories", {}, None, 200),
        ("GET", f"{T}/products/brands", {}, None, 200),
        ("GET", f"{T}/products/{{product_id}}/label", {"product_id": "product"}, None, 200),
        ("POST", f"{T}/products/labels", {}, lambda f: {"items": [{"product_id": f["product"]}]}, 200),
    ]),
    "products: change": (MANAGERS, [
        ("POST", f"{T}/products", {}, lambda f: {"sku": "NEW", "name_en": "N", "name_bn": "N"}, 201),
        ("PATCH", f"{T}/products/{{product_id}}", {"product_id": "product"}, lambda f: {"sell_price": "95"}, 200),
        ("POST", f"{T}/products/categories", {}, lambda f: {"name_en": "Fresh"}, 201),
        ("POST", f"{T}/products/{{product_id}}/variants", {"product_id": "product"},
         lambda f: {"sizes": ["M"]}, 201),
        ("DELETE", f"{T}/products/{{product_id}}", {"product_id": "product"}, None, 204),
    ]),
    "shared catalog": (MANAGERS, [
        ("GET", f"{T}/catalog", {}, None, 200),
        ("POST", f"{T}/catalog/import", {}, lambda f: {"skus": ["STD-RIC-001"]}, 200),
    ]),
    "serial numbers: find": (EVERYONE, [
        ("GET", f"{T}/serials", {}, None, 200),
        ("GET", f"{T}/serials/missing", {}, None, 200),
        ("GET", f"{T}/serials/unnumbered", {}, None, 200),
    ]),
    "serial numbers: change": (MANAGERS, [
        ("POST", f"{T}/serials/register", {}, lambda f: {"product_id": f["product"], "serials": ["X"]}, 400),
        ("POST", f"{T}/serials/lines/{{line_id}}", {"line_id": "product"}, lambda f: {"serials": ["X"]}, 404),
        ("PATCH", f"{T}/serials/{{serial_id}}", {"serial_id": "product"}, lambda f: {"serial_no": "X"}, 404),
        ("POST", f"{T}/serials/{{serial_id}}/take-off", {"serial_id": "product"}, None, 404),
    ]),
    "stock: change": (MANAGERS, [
        ("POST", f"{T}/inventory/receive", {}, lambda f: {"sku": "A", "qty": "5", "unit_cost": "50"}, 201),
        ("POST", f"{T}/inventory/adjust", {}, lambda f: {"sku": "A", "qty": "1"}, 201),
        ("POST", f"{T}/inventory/transfer", {}, lambda f: {
            "sku": "A", "qty": "1", "to_branch_id": f["branch"]}, 201),
        ("PATCH", f"{T}/inventory/batches/{{batch_id}}", {"batch_id": "batch"}, lambda f: {"batch_no": "B1"}, 204),
    ]),
    "stock: history, batches, expiring": (OFFICE, [
        ("GET", f"{T}/inventory/history", {}, None, 200),
        ("GET", f"{T}/inventory/batches?sku=A", {}, None, 200),
        ("GET", f"{T}/inventory/expiring", {}, None, 200),
        ("GET", f"{T}/inventory/transfer/{{tx_id}}/mushak-6-5", {"tx_id": "transfer"}, None, 200),
    ]),
    "low stock and counting": (OFFICE, [
        ("GET", f"{T}/inventory/low-stock", {}, None, 200),
        ("GET", f"{T}/inventory/counts", {}, None, 200),
        ("GET", f"{T}/inventory/counts/{{count_id}}", {"count_id": "count"}, None, 200),
        ("PUT", f"{T}/inventory/counts/{{count_id}}/lines", {"count_id": "count"}, lambda f: {
            "lines": [{"product_id": f["product"], "counted_qty": "5"}]}, 200),
        # One is open already: 409 shows the role was let through.
        ("POST", f"{T}/inventory/counts", {}, lambda f: {}, 409),
    ]),
    "stock count: approve": (MANAGERS, [
        ("POST", f"{T}/inventory/counts/{{count_id}}/approve", {"count_id": "count"}, None, 200),
        ("POST", f"{T}/inventory/counts/{{count_id}}/cancel", {"count_id": "count"}, None, 409),
    ]),
    "suppliers and purchase orders": (OFFICE, [
        ("GET", f"{T}/suppliers", {}, None, 200),
        ("POST", f"{T}/suppliers", {}, lambda f: {"code": "S2", "name_en": "S2"}, 201),
        ("PATCH", f"{T}/suppliers/{{supplier_id}}", {"supplier_id": "supplier"}, lambda f: {"name_en": "New"}, 200),
        ("GET", f"{T}/procurement/po", {}, None, 200),
        ("GET", f"{T}/procurement/payments", {}, None, 200),
        ("GET", f"{T}/vat-deductions?date_from=2027-01-01&date_to=2027-01-31", {}, None, 200),
        ("GET", f"{T}/procurement/returns", {}, None, 200),
        ("POST", f"{T}/procurement/po", {}, lambda f: _po(f, "PO-NEW"), 201),
        ("POST", f"{T}/suppliers/returns", {}, lambda f: {
            "po_id": f["received_po"], "reason": "x", "items": [{"product_id": f["product"], "qty": 1}]}, 201),
    ]),
    "receive a purchase order": (OFFICE, [
        ("POST", f"{T}/procurement/po/{{po_id}}/receive", {"po_id": "open_po"}, None, 200),
    ]),
    "cancel an issued invoice": (MANAGERS, [
        ("POST", f"{T}/invoices/{{id}}/cancel", {"id": "due"}, None, 200),
    ]),
    "sales by day": (OFFICE, [
        ("GET", f"{T}/reports/sales-by-day?date_from=2026-12-01&date_to=2026-12-31", {}, None, 200),
        ("GET", f"{T}/reports/sales?by=product&date_from=2026-12-01&date_to=2026-12-31", {}, None, 200),
        ("GET", f"{T}/reports/due-ages", {}, None, 200),
    ]),
    "books": (OFFICE, [
        ("GET", f"{T}/books/{report}?date_from=2026-12-01&date_to=2026-12-31", {}, None, 200)
        for report in ("trial-balance", "profit-loss", "balance-sheet", "ledger")
    ]),
    "bank accounts for a payment": (EVERYONE, [("GET", f"{T}/accounts/banks", {}, None, 200)]),
    "bank account setup": (MANAGERS, [
        ("POST", f"{T}/accounts/banks", {}, lambda f: {"name": "Second"}, 201),
        ("PUT", f"{T}/accounts/banks/{{bank_id}}", {"bank_id": "bank"}, lambda f: {"name": "Renamed"}, 200),
    ]),
    "accounts list": (OFFICE, [("GET", f"{T}/accounts", {}, None, 200)]),
    "staff list": (MANAGERS, [("GET", f"{T}/staff", {}, None, 200)]),
    "agree to the terms": (("admin",), [
        ("POST", f"{T}/settings/terms", {}, lambda f: {"terms_version": "2026-12-28"}, 200)]),
    "change log": (("admin",), [("GET", f"{T}/audit", {}, None, 200)]),
    "shop data download": (("admin",), [("GET", f"{T}/settings/data-export", {}, None, 200)]),
    "staff pay": (("admin",), [("GET", f"{T}/staff/pay?month=2026-12-01", {}, None, 200)]),
}

# Write routes outside the table, each with its own rule and tests.
EXCEPTIONS = {
    ("PUT", f"{T}/expenses/{{expense_id}}/receipt"): "multipart; test_expense_details",
    ("POST", f"{T}/auth/login"): "no role yet",
    ("PATCH", f"{T}/settings"): "manager",
    ("POST", f"{T}/branches"): "admin",
    ("POST", f"{T}/errors"): "any staff; test_error_reports",
    ("POST", f"{T}/products/{{product_id}}/packs"): "manager (U2)",
    ("PATCH", f"{T}/products/{{product_id}}/packs/{{pack_id}}"): "manager (U2)",
    ("PATCH", f"{T}/branches/{{branch_id}}"): "admin",
    ("POST", f"{T}/staff"): "admin (D2)",
    ("PATCH", f"{T}/staff/{{staff_id}}"): "admin (D2)",
    ("POST", f"{T}/staff/{{staff_id}}/payments"): "admin (R3, test_staff_pay.py)",
    ("POST", f"{T}/accounts/transfer"): "accountant (D2)",
    ("POST", f"{T}/shifts/{{shift_id}}/close"): "own shift or manager (U6, test_shifts.py)",
    ("POST", f"{T}/accounts/opening"): "admin (T3, test_opening_balances.py)",
    ("POST", f"{T}/import"): "manager (U11, test_excel_import.py)",
    ("POST", f"{T}/procurement/payments"): "accountant (D2)",
    ("POST", f"{T}/vat-deductions"): "accountant (D55, test_vat_deductions.py)",
    ("POST", f"{T}/vat-deductions/{{deduction_id}}/certificate"): "accountant (D55, test_vat_deductions.py)",
    ("POST", f"{T}/customers/collections/{{collection_id}}/apply"): "accountant (S3)",
    ("POST", f"{T}/maintenance/ledger-reconcile"): "manager",
    ("POST", f"{T}/invoices/{{id}}/buyer"): "accountant (V1, test_party_tax.py)",
    ("POST", f"{T}/invoices/{{id}}/checkout-link"): "everyone, part of selling",
    ("POST", f"{T}/payments"): "everyone, part of selling",
    ("POST", f"{T}/quotations"): "everyone (D55, test_quotations.py)",
    ("POST", f"{T}/quotations/{{quotation_id}}/invoice"): "everyone (D55, test_quotations.py)",
    ("POST", f"{T}/orders/{{order_id}}/accept"): "everyone (D52, test_storefront_orders.py)",
    ("POST", f"{T}/orders/{{order_id}}/reject"): "everyone (D52, test_storefront_orders.py)",
    ("POST", f"{T}/orders/{{order_id}}/progress"): "everyone (D52, test_storefront_orders.py)",
    ("POST", f"{T}/payments/ipn/{{gateway}}"): "the payment gateway",
    ("POST", f"{T}/payments/{{payment_id}}/resolve-review"): "manager",
    ("POST", f"{T}/payments/{{payment_id}}/refunds"): "manager",
    ("PATCH", f"{T}/products/categories/{{category_id}}"): "manager (U13, test_money_voids.py)",
    ("DELETE", f"{T}/products/categories/{{category_id}}"): "manager (U13, test_money_voids.py)",
    ("POST", f"{T}/auth/password"): "everyone, own password (U13, test_money_voids.py)",
    ("POST", f"{T}/customers/collections/{{collection_id}}/void"): "by role (U13, test_money_voids.py)",
    ("PATCH", f"{T}/customers/collections/{{collection_id}}"): "admin (U13, test_money_voids.py)",
    ("POST", f"{T}/invoices/{{id}}/advances"): "everyone, part of selling",
    ("POST", f"{T}/invoices/{{id}}/advances/{{advance_id}}/return"): "manager",
    ("POST", f"{T}/invoices/payments/{{settlement_id}}/void"): "by role (U13, test_money_voids.py)",
    ("PATCH", f"{T}/invoices/payments/{{settlement_id}}"): "admin (U13, test_money_voids.py)",
    ("POST", f"{T}/expenses/{{expense_id}}/void"): "by role (U13, test_money_voids.py)",
    ("PATCH", f"{T}/expenses/{{expense_id}}"): "admin (U13, test_money_voids.py)",
    ("POST", f"{T}/procurement/payments/{{payment_id}}/void"): "by role (U13, test_money_voids.py)",
    ("PATCH", f"{T}/procurement/payments/{{payment_id}}"): "admin (U13, test_money_voids.py)",
    ("POST", f"{T}/invoices/{{id}}/replace"): "admin (U13, test_money_voids.py)",
    ("PATCH", f"{T}/inventory/changes/{{tx_id}}"): "admin (U13, test_money_voids.py)",
    ("POST", f"{T}/expenses/categories"): "manager (U13, test_money_voids.py)",
    ("PATCH", f"{T}/expenses/categories/{{category_id}}"): "manager (U13, test_money_voids.py)",
    ("PATCH", f"{T}/accounts/transfers/{{transfer_id}}"): "admin (U13, test_money_voids.py)",
    ("PATCH", f"{T}/procurement/po/{{po_id}}"): "manager (U13, test_money_voids.py)",
    ("POST", f"{T}/procurement/po/{{po_id}}/cancel"): "manager (U13, test_money_voids.py)",
    ("POST", f"{T}/procurement/po/{{po_id}}/close"): "accountant (V2, test_purchase_vat.py)",
}


def _po(f, number):
    return {"supplier_id": f["supplier"], "po_no": number,
            "lines": [{"product_id": f["product"], "qty": "2", "unit_cost": "50"}]}


async def _things(client, db, tenant) -> dict:
    """One of everything the calls need, made by the shop's admin."""
    async def make(path, body):
        made = await client.post(f"{T}{path}", json=body)
        assert made.status_code in (200, 201), made.text
        return made.json()

    f = {"product": await _product(client), "customer": await _customer(client, "C1")}
    f["draft"] = (await _invoice(client, f["product"], issue=False))["id"]
    f["other_draft"] = (await _invoice(client, f["product"], issue=False))["id"]
    f["due"] = (await _invoice(client, f["product"], customer=f["customer"]))["id"]
    f["supplier"] = str((await make("/suppliers", {"code": "S1", "name_en": "S1"}))["id"])
    f["open_po"] = (await make("/procurement/po", _po(f, "PO-1")))["id"]
    f["received_po"] = (await make("/procurement/po", _po(f, "PO-2")))["id"]
    await make(f"/procurement/po/{f['received_po']}/receive", {})
    f["branch"] = (await make("/branches", {"name": "Two", "code": "TWO"}))["id"]
    f["transfer"] = (await make("/inventory/transfer", {"sku": "A", "qty": "1", "to_branch_id": f["branch"]}))["id"]
    f["batch"] = (await client.get(f"{T}/inventory/batches?sku=A")).json()[0]["id"]
    f["expense_category"] = str(await db.fetchval(
        "INSERT INTO tenant_data.expense_categories (tenant_id, name_en, name_bn)"
        " VALUES ($1, 'Rent', 'Rent') RETURNING id", tenant))
    f["count"] = (await make("/inventory/counts", {}))["id"]
    f["template"] = (await make(
        "/expenses/templates", {"category_id": f["expense_category"], "amount": "100", "day_of_month": 1}))["id"]
    f["bank"] = (await make("/accounts/banks", {"name": "City"}))["id"]
    return f


@needs_db
@pytest.mark.parametrize("role", ROLES)
@pytest.mark.parametrize("row", ROWS)
async def test_role_table(shop, row, role):  # noqa: F811
    client, db, tenant = shop
    allowed, calls = ROWS[row]
    f = await _things(client, db, tenant)
    _id, _name, auth = await _staff(client, role)

    for method, route, ids, body, answer in calls:
        path = route.format(**{name: f[thing] for name, thing in ids.items()})
        got = await client.request(method, path, json=body(f) if body else None, headers=auth)
        assert got.status_code == (answer if role in allowed else 403), f"{method} {path}: {got.text[:300]}"

    if row == "cancel an issued invoice":
        status = await db.fetchval("SELECT status FROM tenant_data.invoices WHERE id = $1", UUID(f["due"]))
        assert status == ("cancelled" if role in allowed else "issued")


@needs_db
async def test_cashier_never_sees_the_buying_price(shop):  # noqa: F811
    client, _db, _tenant = shop
    product = await _product(client)
    staff_id, _name, auth = await _staff(client, "accountant")

    async def prices():
        listed = (await client.get(f"{T}/products", headers=auth)).json()
        one = (await client.get(f"{T}/products/{product}", headers=auth)).json()
        assert all(Decimal(p["sell_price"]) == Decimal("89.90") for p in [*listed, one])
        return [p["buy_price"] for p in [*listed, one]]

    assert [Decimal(p) for p in await prices()] == [50, 50]
    # The same token, after the role changed in the database.
    assert (await _change(client, staff_id, role="cashier")).status_code == 200
    assert await prices() == [None, None]


@needs_db
async def test_cashier_cannot_cancel_a_paid_invoice(shop):  # noqa: F811
    client, _db, _tenant = shop
    invoice = await _invoice(client, await _product(client))
    assert (await _pay(client, invoice["id"], "40")).status_code == 201
    _id, _name, auth = await _staff(client, "cashier")
    path = f"{T}/invoices/{invoice['id']}/cancel"
    assert (await client.post(path, headers=auth)).status_code == 403
    assert (await client.post(path)).status_code == 409


def _flat(routes):
    # Newer FastAPI versions keep each included router as one nested entry.
    for route in routes:
        inner = getattr(route, "original_router", None)
        if inner is not None:
            yield from _flat(inner.routes)
        else:
            yield route


def test_every_write_route_is_in_the_table_or_an_exception():
    from main import app

    writes = {
        (method, route.path)
        for route in _flat(app.routes)
        if getattr(route, "path", "").startswith(f"{T}/")
        for method in (getattr(route, "methods", None) or set()) - {"GET", "HEAD", "OPTIONS"}
    }
    table = {(m, route.split("?")[0]) for _, calls in ROWS.values() for m, route, *_ in calls if m != "GET"}

    assert not table & set(EXCEPTIONS)
    assert writes - table - set(EXCEPTIONS) == set(), "Add the new route to ROWS or EXCEPTIONS"
    assert (table | set(EXCEPTIONS)) - writes == set(), "These routes no longer exist"
