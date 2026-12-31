"""VAT when an advance is received on a draft sale (V32)."""

from __future__ import annotations

import os
from decimal import Decimal
from uuid import UUID, uuid4

import pytest

from scripts.check_books import check_shop
from tests.integration.test_invoice_money import INVOICES
from tests.integration.test_pos_e2e import live_settings  # noqa: F401
from tests.integration.test_sale_integrity import _product, shop  # noqa: F401

pytestmark = pytest.mark.skipif(
    not (
        os.getenv("INTEGRATION_TEST") == "1"
        and os.getenv("MIGRATE_DATABASE_URL")
        and os.getenv("DATABASE_URL")
    ),
    reason="Set INTEGRATION_TEST=1, MIGRATE_DATABASE_URL and DATABASE_URL to run the advance checks",
)

D = Decimal


async def _registered(client, on=True):
    saved = await client.patch("/v1/tenant/settings", json={"vat_registered": on})
    assert saved.status_code == 200, saved.text


async def _draft(client, product) -> dict:
    """Ten of 100 with 7.5% VAT: 1075."""
    made = await client.post(INVOICES, json={
        "invoice_no": f"A-{uuid4().hex[:8]}",
        "lines": [{"product_id": product, "description": "A", "qty": "10", "unit_price": "100",
                   "vat_rate_pct": "7.5"}],
    })
    assert made.status_code == 201, made.text
    assert D(made.json()["total_amount"]) == 1075
    return made.json()


def _take(client, invoice, amount, request_id=None):
    return client.post(f"{INVOICES}/{invoice['id']}/advances", json={
        "amount": amount, "payment_method": "cash", "request_id": request_id or str(uuid4())})


def _back(client, invoice, advance_id, request_id=None):
    return client.post(f"{INVOICES}/{invoice['id']}/advances/{advance_id}/return", json={
        "payment_method": "cash", "request_id": request_id or str(uuid4())})


async def _advances(client, invoice) -> list:
    got = await client.get(f"{INVOICES}/{invoice['id']}/advances")
    assert got.status_code == 200, got.text
    return got.json()


async def _vat(db, tenant) -> tuple:
    """VAT in the register and in the books: they must agree."""
    register = await db.fetchval(
        "SELECT COALESCE(SUM(vat_amount), 0) FROM tenant_data.vat_sales_register_lines WHERE tenant_id = $1", tenant)
    books = await db.fetchval(
        "SELECT COALESCE(SUM(credit - debit), 0) FROM tenant_data.ledger_entries"
        " WHERE tenant_id = $1 AND account_code = '2200'", tenant)
    return register, books


async def _balance(db, tenant, code) -> Decimal:
    return await db.fetchval(
        "SELECT COALESCE(SUM(debit - credit), 0) FROM tenant_data.ledger_entries"
        " WHERE tenant_id = $1 AND account_code = $2", tenant, code)


async def test_vat_is_due_on_the_advance_and_the_invoice_charges_the_rest(shop):  # noqa: F811
    client, db, tenant = shop
    await _registered(client)
    invoice = await _draft(client, await _product(client))
    request = str(uuid4())
    for _ in range(2):
        first = await _take(client, invoice, "215", request)
        assert first.status_code == 201, first.text
    assert D(first.json()["advance_held"]) == 215
    [advance] = await _advances(client, invoice)
    assert (advance["advance_no"], D(advance["vat_amount"]), advance["status"]) == (
        f"{invoice['invoice_no']}-A1", 15, "held")
    assert await _vat(db, tenant) == (15, 15)
    assert await _balance(db, tenant, "2300") == -200
    assert await check_shop(db, tenant) == []
    paper = await client.get(f"{INVOICES}/{invoice['id']}/advances/{advance['id']}/mushak")
    assert paper.status_code == 200 and paper.content.startswith(b"%PDF"), paper.text

    assert (await _take(client, invoice, "860.01")).status_code == 400
    assert (await client.post(f"{INVOICES}/{invoice['id']}/cancel")).status_code == 409

    issued = await client.post(f"{INVOICES}/{invoice['id']}/issue")
    assert issued.status_code == 200, issued.text
    body = issued.json()
    assert (body["status"], D(body["amount_paid"]), D(body["balance_due"]), D(body["advance_held"])) == (
        "partially_paid", 215, 860, 0)
    assert await _vat(db, tenant) == (75, 75)
    assert await _balance(db, tenant, "2300") == 0
    assert await _balance(db, tenant, "1100") == 860
    assert [a["status"] for a in await _advances(client, invoice)] == ["applied"]
    assert await check_shop(db, tenant) == []

    # The advance's own payment is not edited by itself, and its invoice is not replaced.
    settlement = await db.fetchval(
        "SELECT id FROM tenant_data.invoice_settlements WHERE invoice_id = $1", UUID(invoice["id"]))
    voided = await client.post(f"{INVOICES}/payments/{settlement}/void", json={"reason": "wrong entry", "request_id": str(uuid4())})
    assert voided.status_code == 409, voided.text


async def test_an_advance_given_back_takes_its_vat_with_it(shop):  # noqa: F811
    client, db, tenant = shop
    await _registered(client)
    invoice = await _draft(client, await _product(client))
    assert (await _take(client, invoice, "100")).status_code == 201
    assert (await _take(client, invoice, "975")).status_code == 201
    assert await _vat(db, tenant) == (75, 75)
    first, second = await _advances(client, invoice)
    request = str(uuid4())
    for _ in range(2):
        back = await _back(client, invoice, first["id"], request)
        assert back.status_code == 200, back.text
    assert D(back.json()["advance_held"]) == 975
    assert (await _back(client, invoice, first["id"])).status_code == 409
    assert (await _back(client, invoice, second["id"])).status_code == 200
    assert await _vat(db, tenant) == (0, 0)
    assert await _balance(db, tenant, "2300") == 0
    assert await check_shop(db, tenant) == []
    assert (await client.post(f"{INVOICES}/{invoice['id']}/cancel")).status_code == 200


async def test_issue_with_the_rest_paid_at_once(shop):  # noqa: F811
    client, db, tenant = shop
    await _registered(client)
    invoice = await _draft(client, await _product(client))
    assert (await _take(client, invoice, "500")).status_code == 201
    pay = {"amount": "575", "payment_method": "cash", "request_id": str(uuid4())}
    issued = await client.post(f"{INVOICES}/{invoice['id']}/issue", json={"payment": pay})
    assert issued.status_code == 200, issued.text
    assert (issued.json()["status"], D(issued.json()["balance_due"])) == ("paid", 0)
    assert await _vat(db, tenant) == (75, 75)
    assert await check_shop(db, tenant) == []


async def test_only_a_registered_shop_and_only_a_draft(shop):  # noqa: F811
    client, _, _ = shop
    await _registered(client, False)
    invoice = await _draft(client, await _product(client))
    assert (await _take(client, invoice, "100")).status_code == 409
    await _registered(client)
    assert (await client.post(f"{INVOICES}/{invoice['id']}/issue")).status_code == 200
    assert (await _take(client, invoice, "100")).status_code == 409
