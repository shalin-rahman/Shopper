"""Tax numbers of customers and suppliers, and the buyer kept on an invoice, on the scratch database."""

from __future__ import annotations

import os
from uuid import UUID, uuid4

import pytest

from core.clock import shop_today
from tests.integration.test_invoice_money import _collect, _customer, _invoice
from tests.integration.test_pos_e2e import live_settings  # noqa: F401
from tests.integration.test_sale_integrity import _order, _product, shop  # noqa: F401
from tests.integration.test_staff_access import _staff

pytestmark = pytest.mark.skipif(
    not (
        os.getenv("INTEGRATION_TEST") == "1"
        and os.getenv("MIGRATE_DATABASE_URL")
        and os.getenv("DATABASE_URL")
    ),
    reason="Set INTEGRATION_TEST=1, MIGRATE_DATABASE_URL and DATABASE_URL to run the tax number checks",
)

T = "/v1/tenant"
BIN, NID = "0001234560101", "1234567890"


async def _big(client, **extra):
    """An invoice of exactly 200,000 without a product."""
    return await client.post(f"{T}/invoices", json={
        "invoice_no": f"B-{uuid4().hex[:8]}",
        "lines": [{"description": "Freezer", "qty": "1", "unit_price": "200000"}], **extra})


async def _till_sale(client, price="200000", **extra) -> dict:
    """A till sale of one piece at this price, as the invoice list shows it."""
    product = await _product(client, uuid4().hex[:6])
    order = {**_order(product), **extra}
    line = {**order["items"][0], "quantity": 1, "unitPrice": price, "vatRatePct": "0", "vatAmount": "0"}
    order |= {"items": [line], "total": price, "subtotal": price, "taxAmount": "0", "discount": "0",
              "amountPaid": "0", "paymentMethod": "credit"}
    sent = await client.post(f"{T}/pos/offline-punch", json=[order])
    assert sent.json()["synced_count"] == 1, sent.text
    rows = (await client.get(f"{T}/invoices", params={"q": order["orderNumber"]})).json()
    return rows[0]


async def _register(db, invoice_no):
    return [tuple(r) for r in await db.fetch(
        "SELECT buyer_name_en, tin FROM tenant_data.vat_sales_register_lines WHERE invoice_no = $1", invoice_no)]


@pytest.mark.parametrize("who, code", [("customers", "C1"), ("suppliers", "S1")])
async def test_numbers_are_saved_kept_and_cleared(shop, who, code):  # noqa: F811
    client, _db, _tenant = shop
    made = await client.post(f"{T}/{who}", json={"code": code, "name_en": "A", "bin": "০০০১২৩৪৫৬-০১০১", "nid": NID})
    assert made.status_code == 201, made.text
    path = f"{T}/{who}/{made.json()['id']}"

    kept = (await client.patch(path, json={"phone": "01711"})).json()
    assert (kept["bin"], kept["nid"], kept["tin"], kept["phone"]) == (BIN, NID, None, "01711")
    cleared = (await client.patch(path, json={"bin": None, "tin": "123456789012"})).json()
    assert (cleared["bin"], cleared["nid"], cleared["tin"]) == (None, NID, "123456789012")
    assert (await client.patch(path, json={"nid": "123"})).status_code == 422

    listed = (await client.get(f"{T}/{who}")).json()
    row = (listed if isinstance(listed, list) else listed["items"])[0]
    assert (row["bin"], row["nid"], row["tin"]) == (None, NID, "123456789012")


async def test_a_new_customer_on_the_invoice_brings_the_number(shop):  # noqa: F811
    client, _db, _tenant = shop
    refused = await _big(client, customer_data={"code": "N1", "name_en": "New"})
    assert refused.status_code == 400
    made = await _big(client, customer_data={"code": "N1", "name_en": "New", "nid": NID})
    assert made.status_code == 201, made.text
    customer, = (await client.get(f"{T}/customers")).json()
    assert (customer["nid"], customer["name_bn"]) == (NID, "New")


async def test_issue_checks_the_number_again_and_keeps_the_buyer(shop):  # noqa: F811
    client, db, _tenant = shop
    customer = await _customer(client, "C1")
    path = f"{T}/customers/{customer}"
    await client.patch(path, json={"name_en": "Rahim Traders", "billing_address_en": "Old Road", "bin": BIN})
    draft = (await _big(client, customer_id=customer)).json()
    assert draft["buyer_bin"] is None

    await client.patch(path, json={"bin": None})
    assert (await client.post(f"{T}/invoices/{draft['id']}/issue")).status_code == 400
    await client.patch(path, json={"bin": BIN})
    issued = await client.post(f"{T}/invoices/{draft['id']}/issue")
    assert issued.status_code == 200, issued.text

    await client.patch(path, json={"name_en": "Other", "billing_address_en": "New Road", "bin": None, "nid": NID})
    after = (await client.get(f"{T}/invoices/{draft['id']}")).json()
    assert (after["buyer_name_en"], after["buyer_address_en"], after["buyer_bin"], after["buyer_nid"]) == (
        "Rahim Traders", "Old Road", BIN, None)
    assert after["buyer_number_missing"] is False
    receipt = (await client.get(f"{T}/receipts/{draft['id']}")).text
    assert "Cust: Rahim Traders" in receipt and f"BIN: {BIN}" in receipt and "Other" not in receipt
    for paper in (f"{T}/receipts/{draft['id']}/pdf", f"{T}/invoices/{draft['id']}/mushak"):
        assert (await client.get(paper)).content.startswith(b"%PDF")
    assert await _register(db, draft["invoice_no"]) == [("Rahim Traders", BIN)]

    today = shop_today()
    line, = (await client.get(f"{T}/reports/mushak-6-10?month={today.month}&year={today.year}")).json()["lines"]
    assert (line["buyer_name_en"], line["buyer_address"], line["buyer_number"]) == ("Rahim Traders", "Old Road", BIN)

    # The reversal carries the same buyer as the sale.
    assert (await client.post(f"{T}/invoices/{draft['id']}/cancel")).status_code == 200
    assert await _register(db, draft["invoice_no"]) == [("Rahim Traders", BIN)] * 2


async def test_a_draft_prints_the_customer_as_they_are_now(shop):  # noqa: F811
    client, _db, _tenant = shop
    customer = await _customer(client, "C1")
    draft = await _invoice(client, await _product(client), issue=False, customer=customer)
    await client.patch(f"{T}/customers/{customer}", json={"name_en": "Renamed"})
    assert "Cust: Renamed" in (await client.get(f"{T}/receipts/{draft['id']}")).text


async def test_a_big_till_sale_is_listed_until_its_buyer_is_filled_in(shop):  # noqa: F811
    client, db, _tenant = shop
    small = await _till_sale(client, "199999.99")
    big = await _till_sale(client, customerName="Rahim")
    assert (small["buyer_number_missing"], big["buyer_number_missing"]) == (False, True)

    async def missing():
        return [i["id"] for i in (await client.get(f"{T}/invoices?buyer_missing=true")).json()]

    assert await missing() == [big["id"]]
    path = f"{T}/invoices/{big['id']}/buyer"
    assert (await client.post(path, json={"name": "Rahim"})).status_code == 422

    _id, _name, cashier = await _staff(client, "cashier")
    assert (await client.post(path, json={"nid": NID}, headers=cashier)).status_code == 403

    body = {"name": "Md. Rahim", "address": "Bazar Road", "nid": "১২৩৪৫৬৭৮৯০"}
    for _ in range(2):  # The second is the same request, sent again.
        filled = await client.post(path, json=body)
        assert filled.status_code == 200, filled.text
        assert (filled.json()["buyer_name_en"], filled.json()["buyer_nid"]) == ("Md. Rahim", NID)
    assert await missing() == []
    assert await _register(db, big["invoice_no"]) == [("Md. Rahim", NID)]

    # An accountant only fills in what is missing.
    _id, _name, accountant = await _staff(client, "accountant")
    refused = await client.post(path, json={"nid": "9999999999"}, headers=accountant)
    assert (refused.status_code, refused.json()["detail"]) == (409, "Only a manager can correct a stored buyer number")
    assert (await client.post(path, json=body, headers=accountant)).status_code == 200


async def _names(db, invoice) -> tuple:
    return tuple(await db.fetchrow(
        "SELECT buyer_name_en, buyer_name_bn FROM tenant_data.invoices WHERE id = $1", UUID(invoice["id"])))


async def test_a_manager_corrects_a_stored_number_on_every_paper(shop):  # noqa: F811
    client, db, _tenant = shop
    customer = await _customer(client, "C1")
    await client.patch(f"{T}/customers/{customer}", json={
        "name_en": "Rahim Traders", "name_bn": "রহিম ট্রেডার্স", "billing_address_en": "Old Road", "bin": BIN})
    product = await _product(client)
    sale = await _invoice(client, product, qty="2", customer=customer)
    other = await _invoice(client, product, customer=customer)
    back = await client.post(f"{T}/invoices/returns", json={
        "invoice_id": sale["id"], "reason": "x", "items": [{"product_id": product, "qty": "1"}]})
    assert back.status_code == 201, back.text
    path = f"{T}/invoices/{sale['id']}/buyer"
    _id, _name, manager = await _staff(client, "manager")

    # The form sends the stored name along; that must not drop the Bangla one.
    fixed = await client.post(path, json={"name": "Rahim Traders", "address": "Old Road", "nid": NID}, headers=manager)
    assert fixed.status_code == 200, fixed.text
    row = fixed.json()
    assert await _names(db, sale) == ("Rahim Traders", "রহিম ট্রেডার্স")
    assert (row["buyer_bin"], row["buyer_nid"], row["buyer_address_en"]) == (None, NID, "Old Road")
    # The sale and its credit note change together; the customer and other invoices do not.
    assert await _register(db, sale["invoice_no"]) == [("Rahim Traders", NID)]
    assert await _register(db, back.json()["note_no"]) == [("Rahim Traders", NID)]
    assert await _register(db, other["invoice_no"]) == [("Rahim Traders", BIN)]
    assert (await client.get(f"{T}/customers")).json()[0]["bin"] == BIN

    assert (await client.post(path, json={"name": "Karim", "nid": NID}, headers=manager)).status_code == 200
    assert await _names(db, sale) == ("Karim", None)

    assert (await client.post(path, json={"name": "Karim"}, headers=manager)).status_code == 422
    assert (await client.post(f"{T}/invoices/{other['id']}/cancel")).status_code == 200
    late = await client.post(f"{T}/invoices/{other['id']}/buyer", json={"nid": NID}, headers=manager)
    assert late.status_code == 409


async def test_a_sale_without_a_name_asks_for_one_and_a_draft_is_refused(shop):  # noqa: F811
    client, _db, _tenant = shop
    sale = await _till_sale(client, customerName=None)
    assert (await client.post(f"{T}/invoices/{sale['id']}/buyer", json={"bin": BIN})).status_code == 400
    draft = await _invoice(client, await _product(client), issue=False)
    refused = await client.post(f"{T}/invoices/{draft['id']}/buyer", json={"name": "A", "bin": BIN})
    assert refused.status_code == 409


async def test_a_till_sale_tied_to_a_customer_takes_the_number_with_the_name(shop):  # noqa: F811
    client, db, _tenant = shop
    customer = await _customer(client, "C1")
    await client.patch(f"{T}/customers/{customer}", json={"name_en": "Karim Traders", "bin": BIN})
    sale = await _till_sale(client, customerName="Karim")
    paid = await _collect(client, customer, sale["id"], "100")
    assert paid.status_code == 201, paid.text
    row = await db.fetchrow(
        "SELECT customer_id, buyer_name_en, buyer_bin FROM tenant_data.invoices WHERE id = $1", UUID(sale["id"]))
    assert tuple(row) == (UUID(customer), "Karim Traders", BIN)
    assert await _register(db, sale["invoice_no"]) == [("Karim Traders", BIN)]


async def test_a_till_sale_tied_to_a_customer_without_a_number_keeps_its_name(shop):  # noqa: F811
    client, _db, _tenant = shop
    customer = await _customer(client, "C1")
    sale = await _till_sale(client, customerName="Karim")
    assert (await _collect(client, customer, sale["id"], "100")).status_code == 201
    after = (await client.get(f"{T}/invoices/{sale['id']}")).json()
    assert (after["buyer_name_en"], after["buyer_number_missing"]) == ("Karim", True)
