"""Pay, collect and refund on an invoice, on the scratch database."""

from __future__ import annotations

import asyncio
import os
from decimal import Decimal
from uuid import UUID, uuid4

import pytest

from core.clock import shop_today
from routers.auth import pwd_context
from tests.integration.test_pos_e2e import live_settings  # noqa: F401
from tests.integration.test_sale_integrity import _order, _product, _sell, shop  # noqa: F401

pytestmark = pytest.mark.skipif(
    not (
        os.getenv("INTEGRATION_TEST") == "1"
        and os.getenv("MIGRATE_DATABASE_URL")
        and os.getenv("DATABASE_URL")
    ),
    reason="Set INTEGRATION_TEST=1, MIGRATE_DATABASE_URL and DATABASE_URL to run the invoice money checks",
)

INVOICES = "/v1/tenant/invoices"
COLLECTIONS = "/v1/tenant/customers/collections"


async def _invoice(client, product, qty="1", issue=True, customer=None) -> dict:
    """An invoice of 100 per piece, without VAT."""
    made = await client.post(INVOICES, json={
        "invoice_no": f"M-{uuid4().hex[:8]}", "customer_id": customer,
        "lines": [{"product_id": product, "description": "A", "qty": qty, "unit_price": "100"}],
    })
    assert made.status_code == 201, made.text
    if issue:
        issued = await client.post(f"{INVOICES}/{made.json()['id']}/issue")
        assert issued.status_code == 200, issued.text
    return made.json()


async def _customer(client, code) -> str:
    made = await client.post("/v1/tenant/customers", json={"code": code, "name_en": code})
    assert made.status_code == 201, made.text
    return made.json()["id"]


async def _pay(client, invoice_id, amount, request_id=None, **extra):
    return await client.post(f"{INVOICES}/{invoice_id}/payments", json={
        "amount": amount, "payment_method": "cash", "request_id": request_id or str(uuid4()), **extra})


async def _refund(client, invoice_id, amount, request_id=None):
    return await client.post(f"{INVOICES}/{invoice_id}/refunds", json={
        "amount": amount, "payment_method": "cash", "request_id": request_id or str(uuid4())})


async def _collect(client, customer, invoice_id, amount, request_id=None):
    return await client.post(COLLECTIONS, json={
        "customer_id": customer, "invoice_id": str(invoice_id), "amount": amount, "payment_method": "rocket",
        "request_id": request_id or str(uuid4())})


async def _get(client, invoice_id) -> dict:
    return (await client.get(f"{INVOICES}/{invoice_id}")).json()


def _state(invoice) -> tuple:
    return invoice["status"], Decimal(invoice["amount_paid"]), Decimal(invoice["balance_due"])


async def test_invoice_is_paid_in_two_parts_and_a_retry_counts_once(shop):  # noqa: F811
    client, db, _ = shop
    invoice = await _invoice(client, await _product(client))
    request = str(uuid4())

    for _ in range(2):
        first = await _pay(client, invoice["id"], "40", request, payment_method="bkash", reference_no="TX1")
        assert first.status_code == 201, first.text
        assert _state(first.json()) == ("partially_paid", 40, 60)
    rows = await db.fetch(
        "SELECT source, payment_method, reference_no, received_by FROM tenant_data.invoice_settlements"
        " WHERE invoice_id = $1", UUID(invoice["id"]))
    assert len(rows) == 1
    assert tuple(rows[0])[:3] == ("counter", "bkash", "TX1") and rows[0]["received_by"]

    assert (await _pay(client, invoice["id"], "60.01")).status_code == 400
    last = await _pay(client, invoice["id"], "60")
    assert _state(last.json()) == ("paid", 100, 0)
    assert (await _pay(client, invoice["id"], "1")).status_code == 400

    # The same request on another invoice is a mistake, not a retry.
    other = await _invoice(client, await _product(client, "B"))
    assert (await _pay(client, other["id"], "40", request)).status_code == 409


async def test_draft_and_cancelled_invoices_take_no_payment(shop):  # noqa: F811
    client, _, _ = shop
    invoice = await _invoice(client, await _product(client), issue=False)
    assert (await _pay(client, invoice["id"], "10")).status_code == 400
    assert (await client.post(f"{INVOICES}/{invoice['id']}/cancel")).status_code == 200
    assert (await _pay(client, invoice["id"], "10")).status_code == 400


async def test_two_payments_at_once_cannot_overpay(shop):  # noqa: F811
    client, _, _ = shop
    invoice = await _invoice(client, await _product(client))

    answers = await asyncio.gather(*(_pay(client, invoice["id"], "100") for _ in range(2)))

    assert sorted(a.status_code for a in answers) == [201, 400]
    assert _state(await _get(client, invoice["id"])) == ("paid", 100, 0)


async def test_the_same_payment_sent_twice_at_once_is_one_payment(shop):  # noqa: F811
    client, _, _ = shop
    invoice = await _invoice(client, await _product(client))
    request = str(uuid4())

    answers = await asyncio.gather(*(_pay(client, invoice["id"], "30", request) for _ in range(2)))

    assert [a.status_code for a in answers] == [201, 201]
    assert _state(await _get(client, invoice["id"])) == ("partially_paid", 30, 70)


async def test_collection_clears_the_due_and_links_a_till_sale(shop):  # noqa: F811
    client, db, tenant_id = shop
    product = await _product(client)
    rahim, karim = await _customer(client, "RAHIM"), await _customer(client, "KARIM")
    own = await _invoice(client, product, customer=rahim)
    till = await _sell(client, db, _order(product))
    request = str(uuid4())

    for _ in range(2):
        made = await _collect(client, rahim, own["id"], "100", request)
        assert made.status_code == 201, made.text
        assert Decimal(made.json()["unapplied_amount"]) == 0
    assert _state(await _get(client, own["id"])) == ("paid", 100, 0)
    # One collection, and its two ledger sides are equal.
    assert await db.fetchval("SELECT count(*) FROM tenant_data.customer_collections WHERE tenant_id = $1", tenant_id) == 1
    ledger = await db.fetchrow(
        "SELECT SUM(debit) AS d, SUM(credit) AS c FROM tenant_data.ledger_entries"
        " WHERE tenant_id = $1 AND reference_type = 'collection'", tenant_id)
    assert (ledger["d"], ledger["c"]) == (100, 100)

    linked = await _collect(client, rahim, till["id"], "50")
    assert linked.status_code == 201, linked.text
    sale = await _get(client, till["id"])
    assert sale["customer_id"] == rahim and sale["status"] == "partially_paid"

    assert (await _collect(client, karim, till["id"], "10")).status_code == 400
    assert (await _collect(client, rahim, till["id"], "500")).status_code == 400
    without = await client.post(COLLECTIONS, json={
        "customer_id": rahim, "amount": "10", "payment_method": "cash", "request_id": str(uuid4())})
    assert without.status_code == 422


async def test_a_refused_collection_leaves_nothing_behind(shop):  # noqa: F811
    client, db, tenant_id = shop
    till = await _sell(client, db, _order(await _product(client)))
    rahim = await _customer(client, "RAHIM")

    assert (await _collect(client, rahim, till["id"], "500")).status_code == 400

    assert (await _get(client, till["id"]))["customer_id"] is None
    for table in ("customer_collections", "ledger_entries"):
        where = " AND reference_type = 'collection'" if table == "ledger_entries" else ""
        assert await db.fetchval(f"SELECT count(*) FROM tenant_data.{table} WHERE tenant_id = $1{where}", tenant_id) == 0


async def test_an_old_collection_is_applied_up_to_its_amount(shop):  # noqa: F811
    client, db, tenant_id = shop
    product = await _product(client)
    rahim = await _customer(client, "RAHIM")
    first, second = [await _invoice(client, product, customer=rahim) for _ in range(2)]
    old = await db.fetchval(
        "INSERT INTO tenant_data.customer_collections (tenant_id, customer_id, amount, payment_method)"
        " VALUES ($1, $2, 120, 'cash') RETURNING id", tenant_id, UUID(rahim))

    async def apply(invoice, amount, request=None):
        return await client.post(f"{COLLECTIONS}/{old}/apply", json={
            "invoice_id": invoice["id"], "amount": amount, "request_id": request or str(uuid4())})

    request = str(uuid4())
    for _ in range(2):
        done = await apply(first, "100", request)
        assert done.status_code == 200, done.text
        assert Decimal(done.json()["unapplied_amount"]) == 20
    assert _state(await _get(client, first["id"])) == ("paid", 100, 0)

    assert (await apply(second, "20.01")).status_code == 400
    assert _state(await _get(client, second["id"])) == ("issued", 0, 100)
    assert (await apply(second, "20")).status_code == 200
    listed = (await client.get(COLLECTIONS, params={"customer_id": rahim})).json()
    assert [Decimal(c["unapplied_amount"]) for c in listed] == [0]


async def test_return_of_a_paid_sale_is_refunded_once(shop):  # noqa: F811
    client, _, _ = shop
    product = await _product(client)
    invoice = await _invoice(client, product, qty="2")
    assert (await _refund(client, invoice["id"], "1")).status_code == 400
    await _pay(client, invoice["id"], "200")

    body = {"invoice_id": invoice["id"], "reason": "x", "items": [{"product_id": product, "qty": "1"}]}
    assert (await client.post(f"{INVOICES}/returns", json=body)).status_code == 201
    assert Decimal((await _get(client, invoice["id"]))["refund_due"]) == 100
    assert (await _refund(client, invoice["id"], "100.01")).status_code == 400

    request = str(uuid4())
    for _ in range(2):
        back = await _refund(client, invoice["id"], "100", request)
        assert back.status_code == 201, back.text
        assert Decimal(back.json()["refund_due"]) == 0
        assert _state(back.json()) == ("paid", 100, 0)
    assert (await _refund(client, invoice["id"], "1")).status_code == 400


async def test_return_with_refund_is_one_step_and_a_retry_changes_nothing(shop):  # noqa: F811
    client, db, _ = shop
    product = await _product(client)
    invoice = await _invoice(client, product, qty="3")
    await _pay(client, invoice["id"], "300")
    body = {
        "invoice_id": invoice["id"], "reason": "x", "items": [{"product_id": product, "qty": "1"}],
        "refund": {"payment_method": "cash", "request_id": str(uuid4())},
    }

    notes = [await client.post(f"{INVOICES}/returns", json=body) for _ in range(2)]

    assert [n.status_code for n in notes] == [201, 201], notes[1].text
    assert notes[0].json()["id"] == notes[1].json()["id"]
    after = await _get(client, invoice["id"])
    assert _state(after) == ("paid", 200, 0) and Decimal(after["refund_due"]) == 0
    refund = await db.fetchrow(
        "SELECT amount, credit_note_id FROM tenant_data.invoice_refunds WHERE invoice_id = $1", UUID(invoice["id"]))
    assert (refund["amount"], str(refund["credit_note_id"])) == (100, notes[0].json()["id"])


async def test_list_filters_for_the_pickers(shop):  # noqa: F811
    client, db, _ = shop
    product = await _product(client)
    rahim = await _customer(client, "RAHIM")
    due = await _invoice(client, product, customer=rahim)
    paid = await _invoice(client, product, customer=rahim)
    await _pay(client, paid["id"], "100")
    await _invoice(client, product, customer=rahim, issue=False)
    till = await _sell(client, db, _order(product))

    async def ids(**params):
        answer = await client.get(INVOICES, params=params)
        assert answer.status_code == 200, answer.text
        return [i["id"] for i in answer.json()]

    assert await ids(customer_id=rahim, unpaid="true") == [due["id"]]
    assert await ids(no_customer="true", unpaid="true") == [str(till["id"])]
    assert len(await ids()) == 4


async def test_a_till_sale_lists_its_buyer(shop):  # noqa: F811
    """Staff pick a till sale without a customer by the name and phone the till took down."""
    client, db, _ = shop
    order = _order(await _product(client)) | {"customerName": "Rahim", "customerPhone": "01711000000"}
    till = await _sell(client, db, order)

    [row] = (await client.get(INVOICES, params={"no_customer": "true", "unpaid": "true"})).json()
    assert (row["id"], row["buyer_name_en"], row["phone"]) == (str(till["id"]), "Rahim", "01711000000")

    # The public pay link shows the invoice, but not who bought.
    link = (await client.post(f"{INVOICES}/{till['id']}/checkout-link")).json()
    public = await client.get(
        f"/v1/storefront/checkout/{till['id']}", params={"t": link["token"], "e": link["expires"]})
    assert public.status_code == 200, public.text
    assert public.json()["invoice_no"] == row["invoice_no"]
    assert not [key for key in public.json() if key == "phone" or key.startswith("buyer_")]


async def test_other_shops_and_other_branches_are_refused(shop):  # noqa: F811
    client, db, tenant_id = shop
    product = await _product(client)
    invoice = await _invoice(client, product)
    rahim = await _customer(client, "RAHIM")

    other_shop = await db.fetchval(
        "INSERT INTO platform.tenants (subdomain, display_name_en, display_name_bn, status)"
        " VALUES ($1, 'O', 'O', 'active') RETURNING id", f"o{uuid4().hex[:8]}")
    try:
        theirs = await db.fetchval(
            "INSERT INTO tenant_data.invoices (tenant_id, invoice_no, subtotal, total_vat, total_amount,"
            " amount_paid, balance_due, status) VALUES ($1, 'O-1', 10, 0, 10, 0, 10, 'issued') RETURNING id",
            other_shop)
        assert (await _pay(client, theirs, "1")).status_code == 404
        assert (await _refund(client, theirs, "1")).status_code == 404
        assert (await _collect(client, rahim, theirs, "1")).status_code == 404
        assert (await _collect(client, str(uuid4()), invoice["id"], "1")).status_code == 404
        missing = await client.post(f"{COLLECTIONS}/{uuid4()}/apply", json={
            "invoice_id": invoice["id"], "amount": "1", "request_id": str(uuid4())})
        assert missing.status_code == 404
    finally:
        await db.execute("DELETE FROM tenant_data.invoices WHERE tenant_id = $1", other_shop)
        await db.execute("DELETE FROM tenant_data.audit_log WHERE tenant_id = $1", other_shop)
        await db.execute("DELETE FROM platform.tenants WHERE id = $1", other_shop)

    branch = await db.fetchval(
        "INSERT INTO tenant_data.branches (tenant_id, name, code) VALUES ($1, 'B', 'B') RETURNING id", tenant_id)
    await db.execute(
        "INSERT INTO tenant_data.staff (tenant_id, username, password_hash, full_name, role, branch_id)"
        " VALUES ($1, 'cash', $2, 'C', 'cashier', $3)", tenant_id, pwd_context.hash("password-cash"), branch)
    login = await client.post("/v1/tenant/auth/login", json={"username": "cash", "password": "password-cash"})
    client.headers["Authorization"] = f"Bearer {login.json()['access_token']}"
    assert (await _pay(client, invoice["id"], "1")).status_code == 403
    assert (await _refund(client, invoice["id"], "1")).status_code == 403
    assert (await _collect(client, rahim, invoice["id"], "1")).status_code == 403


async def test_a_blank_number_is_given_by_the_server(shop):  # noqa: F811
    client, _, _ = shop
    product = await _product(client)
    body = {"lines": [{"product_id": product, "description": "A", "qty": "1", "unit_price": "100"}]}
    prefix = f"INV-{shop_today():%y%m%d}-"

    async def make(**extra) -> str:
        made = await client.post(INVOICES, json=body | extra)
        assert made.status_code == 201, made.text
        return made.json()["invoice_no"]

    assert await make() == f"{prefix}1"
    assert await make(invoice_no="  ") == f"{prefix}2"
    # A number someone typed by hand is passed over, not refused.
    assert await make(invoice_no=f"{prefix}3") == f"{prefix}3"
    assert await make() == f"{prefix}4"
    assert sorted(await asyncio.gather(*(make() for _ in range(5)))) == [f"{prefix}{n}" for n in range(5, 10)]


async def test_the_same_new_invoice_sent_twice_is_one_draft(shop):  # noqa: F811
    client, _, _ = shop
    product = await _product(client, "ONCE")
    body = {"request_id": str(uuid4()), "lines": [
        {"product_id": product, "description": "A", "qty": "2", "unit_price": "100"}]}

    first, again = await asyncio.gather(client.post(INVOICES, json=body), client.post(INVOICES, json=body))
    assert (first.status_code, again.status_code) == (201, 201), (first.text, again.text)
    assert first.json()["id"] == again.json()["id"]
    assert (await client.post(INVOICES, json=body)).json()["invoice_no"] == first.json()["invoice_no"]

    other = await client.post(INVOICES, json=body | {"lines": [body["lines"][0] | {"qty": "3"}]})
    assert other.status_code == 409 and "request id" in other.json()["detail"]
    # Without an id, as old clients send it, each request is its own draft.
    body.pop("request_id")
    assert (await client.post(INVOICES, json=body)).json()["id"] != first.json()["id"]
