"""VAT deducted at source and Mushak 6.6 (D55)."""
from __future__ import annotations

import asyncio
import os
from datetime import timedelta
from decimal import Decimal
from uuid import uuid4

import pytest

from core.clock import shop_today
from tests.integration.test_ledger_purchases import _check_sources
from tests.integration.test_pos_e2e import live_settings  # noqa: F401
from tests.integration.test_purchase_vat import _order_of, _receive, _registered
from tests.integration.test_repeated_requests import _supplier
from tests.integration.test_sale_integrity import _product, shop  # noqa: F401

pytestmark = pytest.mark.skipif(
    not (
        os.getenv("INTEGRATION_TEST") == "1"
        and os.getenv("MIGRATE_DATABASE_URL")
        and os.getenv("DATABASE_URL")
    ),
    reason="Set INTEGRATION_TEST=1, MIGRATE_DATABASE_URL and DATABASE_URL to run the VAT deduction checks",
)

T = "/v1/tenant"
V = f"{T}/vat-deductions"


async def _bought(client) -> tuple[str, dict]:
    """A supplier with a BIN, and goods of 500 with VAT of 75 on invoice INV-9."""
    await _registered(client)
    supplier = await _supplier(client)
    saved = await client.patch(f"{T}/suppliers/{supplier}", json={"bin": "0012345678901"})
    assert saved.status_code == 200, saved.text
    po = await _order_of(client, supplier, (await _product(client), "10", "50"))
    await _receive(client, po, supplier_invoice_no="INV-9", lines=[
        {"line_id": po["lines"][0]["id"], "qty": "10", "vat_rate": "15"}])
    return supplier, po


def _body(supplier, po=None, deducted="50", **line) -> dict:
    return {"request_id": str(uuid4()), "supplier_id": supplier, "po_id": po and po["id"], "lines": [
        {"invoice_no": "INV-9", "invoice_date": str(shop_today()), "value": "575", "vat": "75", "deducted": deducted,
         **line}]}


async def _record(client, body) -> dict:
    made = await client.post(V, json=body)
    assert made.status_code == 201, made.text
    return made.json()


async def _register(client) -> dict:
    day = str(shop_today())
    got = await client.get(V, params={"date_from": day, "date_to": day})
    assert got.status_code == 200, got.text
    return got.json()


async def _vat_owed(db, tenant) -> Decimal:
    return await db.fetchval(
        "SELECT COALESCE(SUM(credit - debit), 0) FROM tenant_data.ledger_entries"
        " WHERE tenant_id = $1 AND account_code = '2200'", tenant)


@pytest.mark.asyncio
async def test_a_deduction_lowers_the_due_and_is_certified_once(shop):  # noqa: F811
    client, db, tenant = shop
    supplier, po = await _bought(client)
    [found] = (await client.get(f"{V}/candidates", params={"supplier_id": supplier})).json()
    assert (found["invoice_no"], Decimal(found["value"]), Decimal(found["vat"]), Decimal(found["already_deducted"])) == (
        "INV-9", Decimal("575"), Decimal("75"), Decimal("0"))

    body = _body(supplier, po)
    before = await _vat_owed(db, tenant)
    made, again = await asyncio.gather(_record(client, body), _record(client, body))
    assert made["id"] == again["id"]
    assert made["payment_no"].startswith("VD-") and made["payment_no"].endswith("-0001")
    assert await _vat_owed(db, tenant) - before == Decimal("50")
    order = await db.fetchrow("SELECT balance_due FROM tenant_data.purchase_orders WHERE id = $1::uuid", po["id"])
    assert order["balance_due"] == Decimal("525")
    await _check_sources(db, tenant)
    assert (await client.post(V, json={**body, "lines": [{**body["lines"][0], "deducted": "49"}]})).status_code == 409

    # No paper before the money is in the treasury.
    assert (await client.get(f"{V}/{made['id']}/pdf")).status_code == 409
    deposit = {"deposit_method": "treasury_challan", "deposit_ref": "T-1", "deposited_on": str(shop_today())}
    late = {**deposit, "deposited_on": str(shop_today() + timedelta(days=1))}
    assert (await client.post(f"{V}/{made['id']}/certificate", json=late)).status_code == 400
    issued = await asyncio.gather(*(client.post(f"{V}/{made['id']}/certificate", json=deposit) for _ in range(2)))
    assert [r.status_code for r in issued] == [200, 200], issued[0].text
    assert len({r.json()["certificate_no"] for r in issued}) == 1
    assert issued[0].json()["certificate_no"].startswith("VDS-")
    paper = await client.get(f"{V}/{made['id']}/pdf")
    assert paper.status_code == 200 and paper.content.startswith(b"%PDF")

    second = await _record(client, _body(supplier, po, "25", invoice_no=" inv-9 "))
    assert second["payment_no"].endswith("-0002")
    over = await client.post(V, json=_body(supplier, po, "1"))
    assert over.status_code == 409 and "already deducted" in over.json()["detail"]
    register = await _register(client)
    assert register["total"] == 2
    assert Decimal(register["totals"]["total_deducted"]) == Decimal("75")
    assert register["totals"]["waiting"] == 1
    day = str(shop_today())
    for kind in ("xlsx", "pdf"):
        file = await client.get(V, params={"date_from": day, "date_to": day, "format": kind, "lang": "bn"})
        assert file.status_code == 200 and file.content


@pytest.mark.asyncio
async def test_a_cancelled_deduction_keeps_its_number_but_not_its_amount(shop):  # noqa: F811
    client, db, tenant = shop
    supplier, po = await _bought(client)
    before = await _vat_owed(db, tenant)
    made = await _record(client, _body(supplier, po, "75"))
    issued = await client.post(f"{V}/{made['id']}/certificate", json={
        "deposit_method": "return_adjustment", "deposited_on": str(shop_today())})
    assert issued.status_code == 200, issued.text
    path = f"{T}/procurement/payments/{made['payment_id']}"
    changed = await client.patch(path, json={"amount": "10", "reason": "wrong amount", "request_id": str(uuid4())})
    assert changed.status_code == 409 and "VAT deduction" in changed.json()["detail"]
    gone = await client.post(f"{path}/void", json={"reason": "wrong supplier", "request_id": str(uuid4())})
    assert gone.status_code == 200, gone.text
    assert await _vat_owed(db, tenant) == before
    await _check_sources(db, tenant)

    register = await _register(client)
    assert register["items"][0]["cancelled"] and register["items"][0]["certificate_no"]
    assert Decimal(register["totals"]["total_deducted"]) == 0
    assert (await client.get(f"{V}/{made['id']}/pdf")).status_code == 200
    # The invoice is free again, and the next certificate does not take the old number.
    fresh = await _record(client, _body(supplier, po, "75"))
    issued = await client.post(f"{V}/{fresh['id']}/certificate", json={
        "deposit_method": "return_adjustment", "deposited_on": str(shop_today())})
    assert issued.json()["certificate_no"].endswith("-0002")


@pytest.mark.asyncio
async def test_what_may_not_be_deducted(shop):  # noqa: F811
    client, db, tenant = shop
    supplier, po = await _bought(client)
    tomorrow = str(shop_today() + timedelta(days=1))
    assert (await client.post(V, json=_body(supplier, po, invoice_date=tomorrow))).status_code == 400
    assert (await client.post(V, json=_body(str(uuid4())))).status_code == 404
    assert (await client.post(V, json=_body(supplier, po, "9000", value="99000", vat="9000"))).status_code == 409
    plain = await _supplier(client, "S2")
    no_bin = await client.post(V, json=_body(plain))
    assert no_bin.status_code == 409 and "BIN" in no_bin.json()["detail"]
    await _registered(client, False)
    assert (await client.post(V, json=_body(supplier, po))).status_code == 409
    assert await db.fetchval("SELECT count(*) FROM tenant_data.vat_deductions WHERE tenant_id = $1", tenant) == 0
    # A refused one uses up no number.
    assert await db.fetchval("SELECT count(*) FROM tenant_data.vat_deduction_counters WHERE tenant_id = $1", tenant) == 0


async def test_one_invoice_has_one_vat_amount(shop):  # noqa: F811
    client, _db, _tenant = shop
    supplier, po = await _bought(client)
    await _record(client, _body(supplier, po, "25"))
    other = await client.post(V, json=_body(supplier, po, "25", vat="80"))
    assert other.status_code == 409 and "entered before with VAT 75.00" in other.text, other.text

    twice = _body(supplier, po, "10")
    line = twice["lines"][0]
    # Two dates that are always in the same VAT year: a day apart, on the side away from 1 July.
    day = shop_today()
    near = day - timedelta(days=1) if (day.month, day.day) != (7, 1) else day
    twice["lines"].append({**line, "invoice_no": "inv-9", "invoice_date": str(near)})
    assert (await client.post(V, json=twice)).status_code == 422
