"""Shifts: the cash that should be in the drawer, its count, late till sales and the day-end report."""
from __future__ import annotations

from decimal import Decimal
from uuid import uuid4

import pytest

from scripts.check_books import check_shop
from tests.integration.test_invoice_money import _customer, _invoice, _pay, _refund
from tests.integration.test_repeated_requests import _category, _made, _supplier
from tests.integration.test_role_matrix import _staff, needs_db
from tests.integration.test_sale_integrity import (  # noqa: F401
    _order, _product, _return, live_settings, shop,
)

T = "/v1/tenant"
D = Decimal
pytestmark = needs_db


async def _open(client, cash="100", **extra) -> dict:
    opened = await client.post(f"{T}/shifts", json={"opening_cash": cash, **extra})
    assert opened.status_code == 200, opened.text
    return opened.json()


async def _close(client, shift_id, counted, expected=200, **extra) -> dict:
    closed = await client.post(f"{T}/shifts/{shift_id}/close", json={"counted_cash": counted, **extra})
    assert closed.status_code == expected, closed.text
    return closed.json()


async def _punch(client, order) -> None:
    punch = await client.post(f"{T}/pos/offline-punch", json=[order])
    assert punch.status_code == 200 and punch.json()["rejected"] == [], punch.text


async def _posted(db, tenant, code="1000") -> Decimal:
    """What the shift counts put into one account."""
    return await db.fetchval(
        "SELECT COALESCE(SUM(e.debit - e.credit), 0) FROM tenant_data.ledger_entries e"
        " "
        " WHERE e.tenant_id = $1 AND e.reference_type = 'shift' AND e.account_code = $2", tenant, code)


async def test_a_shift_counts_all_cash_once(shop):  # noqa: F811
    client, db, tenant = shop
    product = await _product(client)
    shift_id = str(uuid4())
    opened = await _open(client, id=shift_id)
    # Sent again, or a second one while this is open: the same shift.
    assert (await _open(client, id=shift_id))["id"] == shift_id
    assert (await _open(client, "7"))["id"] == shift_id
    assert D(opened["expected_cash"]) == 100

    await _punch(client, {**_order(product, paid="96.64"), "shiftId": shift_id})                      # +96.64
    invoice = await _invoice(client, product)
    assert (await _pay(client, invoice["id"], "100")).status_code == 201                # +100
    wallet = await client.post(f"{T}/invoices/{(await _invoice(client, product))['id']}/payments",
                               json={"amount": "10", "payment_method": "bkash", "request_id": str(uuid4())})
    assert wallet.status_code == 201, wallet.text                                       # not in the drawer
    customer = await _customer(client, "C1")
    due = await _invoice(client, product, customer=customer)
    await _made(client, "/customers/collections", {                                     # +30
        "customer_id": customer, "invoice_id": due["id"], "amount": "30", "payment_method": "cash",
        "request_id": str(uuid4())})
    await _return(client, invoice["id"], product, 1)
    assert (await _refund(client, invoice["id"], "40")).status_code == 201              # -40
    await _made(client, "/expenses", {                                                  # -10
        "category_id": await _category(db, tenant), "amount": "10", "payment_method": "cash"})
    await _made(client, "/inventory/receive", {"sku": "A", "qty": "2", "unit_cost": "25", "paid_by": "cash"})  # -50
    await _made(client, "/procurement/payments", {                                      # -20
        "supplier_id": await _supplier(client), "payment_no": "SP-1", "amount": "20", "payment_method": "cash",
        "is_advance": True})
    for source, target, amount in (("1000", "1001", "15"), ("3000", "1000", "5")):      # -15 +5
        await _made(client, "/accounts/transfer", {
            "from_account_code": source, "to_account_code": target, "amount": amount})

    current = (await client.get(f"{T}/shifts/current")).json()["shift"]
    assert D(current["expected_cash"]) == D("196.64"), current["cash"]

    closed = await _close(client, shift_id, "190", note="short")
    assert (D(closed["expected_cash"]), D(closed["difference"])) == (D("196.64"), D("-6.64"))
    assert await _posted(db, tenant) == D("-6.64") and await _posted(db, tenant, "5002") == D("6.64")
    again = await _close(client, shift_id, "500")
    assert D(again["counted_cash"]) == 190
    assert await _posted(db, tenant) == D("-6.64")
    assert (await client.get(f"{T}/shifts/current")).json()["shift"] is None
    assert await check_shop(db, tenant) == []

    # A till sale of this shift that syncs after the close.
    late = {**_order(product, paid="96.64"), "shiftId": shift_id}
    await _punch(client, late)
    await _punch(client, late)
    after = (await client.get(f"{T}/shifts")).json()["items"][0]
    assert after["changed_after_close"]
    assert (D(after["expected_cash"]), D(after["difference"])) == (D("196.64"), D("-6.64"))
    assert (D(after["late_expected_cash"]), D(after["late_difference"])) == (D("293.28"), D("-103.28"))
    assert await _posted(db, tenant) == D("-103.28")
    assert await check_shop(db, tenant) == []

    report = (await client.get(f"{T}/shifts/day-end")).json()
    [row] = report["cashiers"]
    assert row["sales_count"] == 5 and row["changed_after_close"]
    assert D(row["methods"]["cash"]) == D("283.28") and D(row["methods"]["bkash"]) == 10
    assert (D(row["expected"]), D(row["counted"]), D(row["difference"])) == (D("293.28"), 190, D("-103.28"))
    assert report["total"]["sales"] == row["sales"] and len(report["branches"]) == 1
    sheet = await client.get(f"{T}/shifts/day-end", params={"format": "xlsx"})
    assert sheet.status_code == 200 and sheet.content[:2] == b"PK"


@pytest.mark.parametrize("named", [False, True])
async def test_a_till_sale_without_its_own_shift_is_not_counted(shop, named):  # noqa: F811
    """An old till sends no shift. A shift of someone else does not count either."""
    client, db, tenant = shop
    _id, _name, auth = await _staff(client, "cashier")
    opened = await client.post(f"{T}/shifts", json={"opening_cash": "0"}, headers=auth)
    await _open(client)
    order = _order(await _product(client), paid="96.64")
    if named:
        order["shiftId"] = opened.json()["id"]
    await _punch(client, order)
    assert await db.fetchval(
        "SELECT shift_id FROM tenant_data.invoices WHERE source_order_id = $1", order["id"]) is None
    assert D((await client.get(f"{T}/shifts/current")).json()["shift"]["expected_cash"]) == 100


async def test_a_cashier_sees_and_closes_only_their_own(shop):  # noqa: F811
    client, _db, _tenant = shop
    admins = await _open(client)
    _id, _name, auth = await _staff(client, "cashier")
    assert (await client.get(f"{T}/shifts", headers=auth)).json()["items"] == []
    other = await client.post(f"{T}/shifts/{admins['id']}/close", json={"counted_cash": "0"}, headers=auth)
    assert other.status_code == 404
    mine = (await client.post(f"{T}/shifts", json={"opening_cash": "5"}, headers=auth)).json()
    assert [s["id"] for s in (await client.get(f"{T}/shifts", headers=auth)).json()["items"]] == [mine["id"]]
    # A manager closes it for them.
    assert D((await _close(client, mine["id"], "5"))["difference"]) == 0
