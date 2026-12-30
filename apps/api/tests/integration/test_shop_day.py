"""One shop day from opening to closing through the API, then the books are checked (gate S9).

Every amount in the checks is worked out by hand from the prices below, not read back from the API.
"""

from __future__ import annotations

import asyncio
import os
from datetime import timedelta
from decimal import Decimal
from uuid import UUID, uuid4

import pytest

from core.clock import SHOP_TZ, shop_today
from scripts.check_books import check_shop
from tests.integration.test_invoice_money import COLLECTIONS, INVOICES, _customer, _get, _state
from tests.integration.test_ledger_sales import _balance
from tests.integration.test_pos_e2e import live_settings  # noqa: F401
from tests.integration.test_repeated_requests import _category, _supplier
from tests.integration.test_sale_integrity import shop  # noqa: F401
from tests.integration.test_staff_access import PASSWORD, _auth, _change, _login, _staff

pytestmark = pytest.mark.skipif(
    not (
        os.getenv("INTEGRATION_TEST") == "1"
        and os.getenv("MIGRATE_DATABASE_URL")
        and os.getenv("DATABASE_URL")
    ),
    reason="Set INTEGRATION_TEST=1, MIGRATE_DATABASE_URL and DATABASE_URL to run the shop day",
)

T = "/v1/tenant"
D = Decimal
# sku: (cost, price, VAT %)
PRICES = {"SOAP": ("50", "89.90", "7.5"), "RICE": ("60", "100", "0"), "OIL": ("120", "150", "0")}


async def _ok(call, status=200):
    """The body of an answer that must have this status."""
    answer = await call
    assert answer.status_code == status, answer.text
    return answer.json()


def _order(goods, items, number, paid, method="cash", discount="0", **extra):
    """A sale as the till sends it. items is a list of (sku, pieces, VAT as the till rounds it)."""
    subtotal = sum(D(PRICES[sku][1]) * qty for sku, qty, _ in items)
    vat = sum(D(v) for _, _, v in items)
    return {
        "id": str(uuid4()), "orderNumber": number, "paymentMethod": method, "discount": discount,
        "subtotal": str(subtotal), "taxAmount": str(vat), "total": str(subtotal + vat - D(discount)),
        "amountPaid": paid,
        "items": [{"productId": goods[sku], "productName": sku, "quantity": qty, "unitPrice": PRICES[sku][1],
                   "vatRatePct": PRICES[sku][2], "vatAmount": v} for sku, qty, v in items],
        **extra,
    }


async def _punch(client, headers, *orders):
    return await _ok(client.post(f"{T}/pos/offline-punch", json=list(orders), headers=headers))


async def _web_invoice(client, headers, product, qty):
    made = await _ok(client.post(INVOICES, headers=headers, json={
        "invoice_no": f"W-{uuid4().hex[:8]}",
        "lines": [{"product_id": product, "description": "RICE", "qty": qty, "unit_price": "100"}]}), 201)
    return await _ok(client.post(f"{INVOICES}/{made['id']}/issue", headers=headers))


async def test_one_shop_day(shop):  # noqa: F811
    client, db, tenant = shop
    late_day = shop_today() - timedelta(days=2)

    # The admin opens a second branch and its till; the manager brings in the goods.
    main = await db.fetchval("SELECT id FROM tenant_data.branches WHERE tenant_id = $1 AND is_main", tenant)
    second = (await _ok(client.post(f"{T}/branches", json={"name": "Second", "code": "B2"}), 201))["id"]
    _id, _name, manager = await _staff(client, "manager")
    _id, _name, cashier = await _staff(client, "cashier")
    leaver_id, leaver_name, leaver = await _staff(client, "cashier")
    second_name = f"cashier-{uuid4().hex[:6]}"
    await _ok(client.post(f"{T}/staff", json={
        "username": second_name, "password": PASSWORD, "role": "cashier", "branch_id": second}), 201)
    second_cashier = _auth(await _login(client, second_name))

    goods = {}
    for sku, opening in (("SOAP", 20), ("RICE", 10), ("OIL", 0)):
        cost, price, vat = PRICES[sku]
        goods[sku] = (await _ok(client.post(f"{T}/products", headers=manager, json={
            "sku": sku, "name_en": sku, "name_bn": sku, "buy_price": cost, "sell_price": price,
            "vat_rate_pct": vat, "stock_quantity": opening}), 201))["id"]
    for path, body in (
        ("receive", {"sku": "SOAP", "qty": "30", "unit_cost": "50"}),
        ("adjust", {"sku": "RICE", "qty": "2", "type": "damage"}),
        ("transfer", {"sku": "SOAP", "qty": "10", "to_branch_id": second}),
    ):
        await _ok(client.post(f"{T}/inventory/{path}", headers=manager, json=body), 201)

    # Oil comes from a supplier: most of it is paid by bank, one goes back and one breaks. The rent is paid in cash.
    supplier, rent = await _supplier(client), await _category(db, tenant)
    order = await _ok(client.post(f"{T}/procurement/po", headers=manager, json={
        "supplier_id": supplier, "po_no": "PO-1",
        "lines": [{"product_id": goods["OIL"], "qty": "10", "unit_cost": "120"}]}), 201)
    await _ok(client.post(f"{T}/procurement/po/{order['id']}/receive", headers=manager, json={}))
    for path, body in (
        ("procurement/payments", {"supplier_id": supplier, "po_id": order["id"], "payment_no": "SP-1",
                                  "amount": "700", "payment_method": "bank"}),
        ("suppliers/returns", {"po_id": order["id"], "reason": "Leaks",
                               "items": [{"product_id": goods["OIL"], "qty": "1"}]}),
        ("expenses", {"category_id": rent, "amount": "250", "payment_method": "cash"}),
        ("inventory/adjust", {"sku": "OIL", "qty": "1", "type": "damage"}),
    ):
        await _ok(client.post(f"{T}/{path}", headers=manager, json=body), 201)

    # Two tills sync at the same moment. The first sends a cash sale, a sale on credit and one made
    # two days ago under a number that is already taken. Its answer is lost, so it sends all again.
    cash = _order(goods, [("SOAP", 3, "20.23")], "ORD-1", "289.93")
    credit = _order(goods, [("RICE", 2, "0"), ("SOAP", 1, "6.74")], "ORD-2", "0", "credit", "10",
                    customerName="Karim", customerPhone="01700000009")
    late = _order(goods, [("SOAP", 1, "6.74")], "ORD-1", "96.64",
                  createdAt=f"{late_day.isoformat()}T18:30:00")
    other_till = _order(goods, [("SOAP", 2, "13.49")], "ORD-B2", "193.29")
    first, there = await asyncio.gather(
        _punch(client, cashier, cash, credit, late), _punch(client, second_cashier, other_till))
    again = await _punch(client, cashier, cash, credit, late)
    assert (first["rejected"], there["rejected"], again["rejected"]) == ([], [], [])
    assert first["synced_count"] == again["synced_count"] == 3

    # The second branch has 8 left. That the main branch has more does not help it.
    short = await _punch(client, second_cashier, _order(goods, [("SOAP", 9, "60.68")], "ORD-B3", "0", "credit"))
    assert "Insufficient stock" in short["rejected"][0]["error"][0]["msg"]

    async def sale(order):
        row = await db.fetchrow(
            "SELECT * FROM tenant_data.invoices WHERE tenant_id = $1 AND source_order_id = $2", tenant, order["id"])
        return str(row["id"]), row

    cash_id, cash_row = await sale(cash)
    credit_id, credit_row = await sale(credit)
    _late_id, late_row = await sale(late)
    assert cash_row["invoice_no"] == "ORD-1" and late_row["invoice_no"].startswith("ORD-1-")
    assert late_row["created_at"].astimezone(SHOP_TZ).date() == late_day
    assert (credit_row["status"], credit_row["balance_due"]) == ("issued", D("286.64"))

    # A counter invoice, paid in part.
    part = await _web_invoice(client, cashier, goods["RICE"], "1")
    paid = await _ok(client.post(f"{INVOICES}/{part['id']}/payments", headers=cashier, json={
        "amount": "40", "payment_method": "cash", "request_id": str(uuid4())}), 201)
    assert _state(paid) == ("partially_paid", 40, 60)

    # Karim pays the due in two parts. The first is sent twice.
    karim = await _customer(client, "KARIM")
    request = str(uuid4())
    for amount, request_id in (("200", request), ("200", request), ("86.64", str(uuid4()))):
        await _ok(client.post(COLLECTIONS, headers=cashier, json={
            "customer_id": karim, "invoice_id": credit_id, "amount": amount, "payment_method": "bkash",
            "request_id": request_id}), 201)
    settled = await _get(client, credit_id)
    assert _state(settled) == ("paid", D("286.64"), 0) and settled["customer_id"] == karim

    # One soap of three comes back for cash, and one discounted rice of two over bKash.
    for invoice_id, sku, method in ((cash_id, "SOAP", "cash"), (credit_id, "RICE", "bkash")):
        await _ok(client.post(f"{INVOICES}/returns", headers=cashier, json={
            "invoice_id": invoice_id, "reason": "Unused", "items": [{"product_id": goods[sku], "qty": "1"}],
            "refund": {"payment_method": method, "request_id": str(uuid4())}}), 201)
        assert D((await _get(client, invoice_id))["refund_due"]) == 0

    # A wrong invoice: only the manager can cancel it.
    wrong = await _web_invoice(client, cashier, goods["RICE"], "2")
    assert (await client.post(f"{INVOICES}/{wrong['id']}/cancel", headers=cashier)).status_code == 403
    assert (await _ok(client.post(f"{INVOICES}/{wrong['id']}/cancel", headers=manager)))["status"] == "cancelled"

    # A cashier who left still holds a token, but it no longer sells.
    assert (await _change(client, leaver_id, is_active=False)).status_code == 200
    refused = _order(goods, [("RICE", 1, "0")], "ORD-GONE", "100")
    assert (await client.post(f"{T}/pos/offline-punch", json=[refused], headers=leaver)).status_code == 401
    assert (await _login(client, leaver_name)).status_code == 401

    await _check_invoices(db, tenant)
    await _check_stock(db, tenant, {
        (main, "SOAP"): 20 + 30 - 10 - 3 - 1 - 1 + 1, (UUID(second), "SOAP"): 10 - 2,
        (main, "RICE"): 10 - 2 - 2 - 1 + 1 - 2 + 2, (main, "OIL"): 10 - 1 - 1,
    }, goods)
    await _check_vat_register(client, db, tenant, late_day)
    await _check_summary(client, late_day)

    # Bought 1,200, paid 700, sent back 120. Two rice at 60 and one oil at 120 are lost.
    assert [await _balance(db, tenant, code) for code in ("2100", "5001", "5002")] == [-380, 250, 240]
    assert await check_shop(db, tenant) == []


async def _check_invoices(db, tenant):
    """What is owed is the total less the money, and the money is what was really taken and given back."""
    rows = await db.fetch(
        """
        SELECT i.invoice_no, i.total_amount, i.amount_paid, i.balance_due,
               COALESCE((SELECT SUM(amount) FROM tenant_data.invoice_settlements s
                         WHERE s.invoice_id = i.id AND s.status = 'completed'), 0)
             - COALESCE((SELECT SUM(amount) FROM tenant_data.invoice_refunds r WHERE r.invoice_id = i.id), 0) AS money
        FROM tenant_data.invoices i WHERE i.tenant_id = $1
        """, tenant)
    assert len(rows) == 6, "4 till sales and 2 counter invoices: no repeat, no rejected or refused sale"
    for row in rows:
        due = max(D(0), (row["total_amount"] - row["amount_paid"]).quantize(D("0.01")))
        assert row["balance_due"] == due, dict(row)
        assert row["amount_paid"] == row["money"], dict(row)


async def _check_stock(db, tenant, expected, goods):
    sku_of = {UUID(product): sku for sku, product in goods.items()}
    levels = {
        (r["branch_id"], sku_of[r["product_id"]]): r["quantity"] for r in await db.fetch(
            "SELECT branch_id, product_id, quantity FROM tenant_data.stock_levels WHERE tenant_id = $1", tenant)}
    assert levels == expected

    moved = {
        (r["branch_id"], sku_of[r["product_id"]]): r["net"] for r in await db.fetch(
            """
            SELECT branch_id, product_id, SUM(CASE transaction_type
                WHEN 'in' THEN quantity WHEN 'transfer_in' THEN quantity
                WHEN 'out' THEN -quantity WHEN 'transfer_out' THEN -quantity END) AS net
            FROM tenant_data.stock_transactions WHERE tenant_id = $1 GROUP BY branch_id, product_id
            """, tenant)}
    assert moved == expected, "stock is not what the movements add up to"

    for product in await db.fetch(
        """
        SELECT p.sku, p.stock_quantity,
               (SELECT SUM(quantity_remaining) FROM tenant_data.cost_layers c WHERE c.product_id = p.id) AS costed
        FROM tenant_data.products p WHERE p.tenant_id = $1
        """, tenant):
        total = sum(qty for (_branch, sku), qty in expected.items() if sku == product["sku"])
        assert (product["stock_quantity"], product["costed"]) == (total, total), product["sku"]


async def _check_vat_register(client, db, tenant, first_day):
    register = await _ok(client.get(f"{T}/reports/vat-register", params={
        "start_date": first_day.isoformat(), "end_date": shop_today().isoformat()}))
    sold = await db.fetchrow(
        """
        SELECT SUM(subtotal) AS taxable, SUM(total_vat) AS vat, SUM(discount) AS discount, SUM(total_amount) AS left_over
        FROM tenant_data.invoices WHERE tenant_id = $1 AND status NOT IN ('draft', 'cancelled')
        """, tenant)
    back = await db.fetchrow(
        """
        SELECT SUM(adjustment_amount_taxable) AS taxable, SUM(adjustment_amount_vat) AS vat,
               SUM(discount_amount) AS discount
        FROM tenant_data.credit_notes WHERE tenant_id = $1
        """, tenant)
    sums = {key: D(register[f"total_{name}"]) for key, name in (
        ("taxable", "taxable_value"), ("vat", "vat_amount"), ("discount", "discount_amount"))}
    assert sums == {key: sold[key] - back[key] for key in sums}
    # Sold 929.30 before discount and 47.20 VAT; 189.90 and 6.74 came back.
    assert (sums["taxable"], sums["vat"]) == (D("739.40"), D("40.46"))
    # The returns already lowered the invoices' own totals.
    assert sum(D(line["total_amount"]) for line in register["lines"]) == sold["left_over"]


async def _check_summary(client, first_day):
    """The home page's numbers for the same days."""
    summary = await _ok(client.get(f"{T}/reports/summary", params={
        "date_from": first_day.isoformat(), "date_to": shop_today().isoformat()}))
    assert (summary["sales_count"], D(summary["sales_total"])) == (5, D("966.50"))
    # 96.64 for the soap. The rice gives back 100 less its half of the discount share: 96.55.
    assert (summary["returns_count"], D(summary["returns_total"]).quantize(D("0.01"))) == (2, D("193.19"))
    assert D(summary["due_created"]) == 60
    assert {m["payment_method"]: (D(m["received"]), D(m["refunded"])) for m in summary["collected"]} == {
        "cash": (D("619.86"), D("96.64")), "bkash": (D("286.64"), D("96.55"))}
    assert D(summary["stock_value"]) == 44 * 50 + 6 * 60 + 8 * 120


async def _open_shift(client, headers, shift, cash):
    await _ok(client.post(f"{T}/shifts", headers=headers, json={"id": shift, "opening_cash": cash}))


async def _made(client, headers, path, body):
    return await _ok(client.post(f"{T}{path}", headers=headers, json=body), 201)


async def _item(client, headers, sku, sell, **extra) -> str:
    return (await _made(client, headers, "/products", {
        "sku": sku, "name_en": sku, "name_bn": sku, "sell_price": sell, "vat_rate_pct": "0", **extra}))["id"]


def _sale(shift, lines, total, tax="0", discount="0", method="cash", paid=None, **extra):
    """A till sale of this shift. A line is (product, qty, price, VAT), plus a dict for a pack."""
    return {
        "id": str(uuid4()), "orderNumber": uuid4().hex[:12], "shiftId": shift, "paymentMethod": method,
        "discount": discount, "subtotal": str(D(total) + D(discount) - D(tax)), "taxAmount": tax,
        "total": total, "amountPaid": total if paid is None else paid,
        "items": [{"productId": product, "productName": "x", "quantity": qty, "unitPrice": price,
                   "vatAmount": vat, "vatRatePct": "7.5" if D(vat) else "0", **(pack[0] if pack else {})}
                  for product, qty, price, vat, *pack in lines],
        **extra,
    }


async def _till(client, headers, *orders):
    answer = await _punch(client, headers, *orders)
    assert (answer["synced_count"], answer["rejected"]) == (len(orders), []), answer


async def _closed_even(client, headers, shift, cash):
    """The drawer holds what the hand-worked sum says: the shift closes with no difference."""
    current = (await _ok(client.get(f"{T}/shifts/current", headers=headers)))["shift"]
    assert D(current["expected_cash"]) == D(cash), current["cash"]
    closed = await _ok(client.post(f"{T}/shifts/{shift}/close", headers=headers, json={"counted_cash": cash}))
    assert (D(closed["expected_cash"]), D(closed["difference"])) == (D(cash), 0)


async def _held(db, goods) -> dict:
    return {name: await db.fetchval("SELECT stock_quantity FROM tenant_data.products WHERE id = $1", UUID(product))
            for name, product in goods.items()}


async def test_a_grocery_day(shop):  # noqa: F811
    """Weighed goods, a box, milk with expiry dates and a sale on credit."""
    client, db, tenant = shop
    _id, _name, manager = await _staff(client, "manager")
    _id, _name, cashier = await _staff(client, "cashier")
    rice = await _item(client, manager, "RICE", "72.50", unit="kg")
    soap = await _item(client, manager, "SOAP", "50")
    milk = await _item(client, manager, "MILK", "95")
    box = (await _made(client, manager, f"/products/{soap}/packs",
                       {"name_en": "box", "factor": 24, "sell_price": "1100"}))["id"]

    supplier = await _supplier(client)
    po = await _made(client, manager, "/procurement/po", {"supplier_id": supplier, "po_no": "PO-G", "lines": [
        {"product_id": rice, "qty": "50", "unit_cost": "60"},
        {"product_id": soap, "pack_id": box, "pack_qty": 2, "pack_cost": "960"}]})
    await _ok(client.post(f"{T}/procurement/po/{po['id']}/receive", headers=manager, json={}))
    await _made(client, manager, "/procurement/payments", {
        "supplier_id": supplier, "po_id": po["id"], "payment_no": "SP-G", "amount": "2000", "payment_method": "bank"})
    # The milk that expires later comes first: the sales must still use the other one first.
    for batch, days, qty in (("LATE", 60, "10"), ("SOON", 10, "5")):
        await _made(client, manager, "/inventory/receive", {
            "sku": "MILK", "qty": qty, "unit_cost": "80", "batch_no": batch,
            "expiry_date": str(shop_today() + timedelta(days=days))})

    shift = str(uuid4())
    await _open_shift(client, cashier, shift, "1000")
    boxed = {"packId": box, "packQty": 1, "packPrice": "1100"}
    credit = _sale(shift, [(rice, "10", "72.50", "0"), (soap, "4", "50", "0")], "925", method="credit", paid="0",
                   customerId=str(uuid4()), newCustomer=True, customerName="Karim", customerPhone="01700000009")
    await _till(
        client, cashier,
        _sale(shift, [(rice, "2.500", "72.50", "0"), (milk, "3", "95", "0")], "466.25"),
        _sale(shift, [(soap, "24", "45.83", "0", boxed)], "1100"),
        _sale(shift, [(rice, "1.250", "72.50", "0")], "90.63"),   # 90.625 as a sale line
        credit,
        _sale(shift, [(milk, "4", "95", "0")], "380", method="bkash"),
    )

    due = await db.fetchrow(
        "SELECT id, customer_id FROM tenant_data.invoices WHERE tenant_id = $1 AND source_order_id = $2",
        tenant, credit["id"])
    await _made(client, cashier, "/customers/collections", {
        "customer_id": str(due["customer_id"]), "invoice_id": str(due["id"]), "amount": "500",
        "payment_method": "cash", "request_id": str(uuid4())})
    assert D((await _get(client, str(due["id"])))["balance_due"]) == 425

    # 1000 + 466.25 + 1100 + 90.63 + 500
    await _closed_even(client, cashier, shift, "3156.88")

    assert await _held(db, {"rice": rice, "soap": soap, "milk": milk}) == {
        "rice": D("36.25"), "soap": 20, "milk": 8}
    left = await db.fetch(
        "SELECT batch_no, quantity_remaining FROM tenant_data.cost_layers"
        " WHERE tenant_id = $1 AND batch_no IS NOT NULL AND quantity_remaining > 0", tenant)
    assert [tuple(row) for row in left] == [("LATE", 8)]
    # 13.75 kg at 60, 28 soaps at 40, 7 milk at 80.
    assert await _balance(db, tenant, "5000") == 2505
    assert await _balance(db, tenant, "4000") == D("-2961.88")
    assert await _balance(db, tenant, "2100") == -2920
    assert await check_shop(db, tenant) == []


async def test_a_cloth_shop_day(shop):  # noqa: F811
    """Sizes and colours, cloth by the goj, discounts, a return and an exchange."""
    client, db, tenant = shop
    _id, _name, manager = await _staff(client, "manager")
    _id, _name, cashier = await _staff(client, "cashier")
    fabric = await _item(client, manager, "FABRIC", "120", unit="গজ")
    style = await _item(client, manager, "SHIRT", "500", buy_price="300", vat_rate_pct="7.5")
    grid = {"sizes": ["M", "L"], "colors": ["লাল", "নীল"]}
    assert await _made(client, manager, f"/products/{style}/variants", grid) == {"created": 4, "skipped": 0}
    variants = {row["sku"]: str(row["id"]) for row in await db.fetch(
        "SELECT sku, id FROM tenant_data.products WHERE tenant_id = $1 AND size IS NOT NULL", tenant)}
    medium, large = variants["SHIRT-M-লাল"], variants["SHIRT-L-লাল"]

    po = await _made(client, manager, "/procurement/po", {
        "supplier_id": await _supplier(client), "po_no": "PO-C", "lines": [
            {"product_id": medium, "qty": "10", "unit_cost": "300"},
            {"product_id": large, "qty": "10", "unit_cost": "300"},
            {"product_id": fabric, "qty": "40", "unit_cost": "80"}]})
    await _ok(client.post(f"{T}/procurement/po/{po['id']}/receive", headers=manager, json={}))

    shift = str(uuid4())
    await _open_shift(client, cashier, shift, "500")
    # 5% off the bill, the cashier's limit: 50 comes off the shirts and 15 off the cloth, then VAT.
    first = _sale(shift, [(medium, "2", "500", "71.25"), (fabric, "2.500", "120", "0")], "1306.25",
                  tax="71.25", discount="65", vatAfterDiscount=True)
    await _till(client, cashier, first)
    first_id = str(await db.fetchval(
        "SELECT id FROM tenant_data.invoices WHERE tenant_id = $1 AND source_order_id = $2",
        tenant, first["id"]))

    metres = await _made(client, cashier, "/invoices", {"invoice_no": "C-1", "discount": "40", "lines": [
        {"product_id": fabric, "description": "Cloth", "qty": "3.25", "unit_price": "120"},
        {"product_id": medium, "description": "Shirt", "qty": "1", "unit_price": "500", "vat_rate_pct": "7.5"}]})
    # 40 off 890 falls 17.53 on the cloth and 22.47 on the shirt: VAT is 7.5% of 477.53.
    assert D(metres["total_amount"]) == D("885.81")
    await _ok(client.post(f"{INVOICES}/{metres['id']}/issue", headers=cashier))
    await _made(client, cashier, f"/invoices/{metres['id']}/payments",
                {"amount": "350", "payment_method": "cash", "request_id": str(uuid4())})

    # One medium shirt comes back with its share of the discount and VAT: 475 + 35.63.
    back = await _made(client, cashier, "/invoices/returns", {
        "invoice_id": first_id, "reason": "Too small", "items": [{"product_id": medium, "qty": 1}],
        "refund": {"payment_method": "cash", "request_id": str(uuid4())}})
    assert D(back["total_adjustment"]) == D("510.63")
    # The buyer takes a large one instead, and a second large one goes out 10% off: over the limit.
    exchange = _sale(shift, [(large, "1", "500", "37.50")], "537.50", tax="37.50")
    generous = _sale(shift, [(large, "1", "500", "33.75")], "483.75", tax="33.75", discount="50",
                     vatAfterDiscount=True)
    await _till(client, cashier, exchange, generous)

    # 500 + 1306.25 + 350 - 510.63 + 537.50 + 483.75
    await _closed_even(client, cashier, shift, "2666.87")

    assert await _held(db, {"medium": medium, "large": large, "fabric": fabric}) == {
        "medium": 8, "large": 8, "fabric": D("34.25")}
    flagged = await _ok(client.get(INVOICES, params={"review": "true"}))
    assert [D(i["total_amount"]) for i in flagged] == [D("483.75")]
    # 4 shirts at 300 stayed sold, and 5.75 goj at 80.
    assert await _balance(db, tenant, "5000") == 1660
    assert await check_shop(db, tenant) == []
