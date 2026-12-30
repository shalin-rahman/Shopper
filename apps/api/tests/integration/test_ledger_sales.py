"""Every sales event posts one balanced journal, on the scratch database. Amounts are worked out by hand."""

from __future__ import annotations

import os
from datetime import timedelta
from decimal import Decimal
from uuid import UUID, uuid4

import pytest

import routers.payments as payments
from core.clock import shop_today
from services.ledger import LedgerError
from tests.integration.test_invoice_money import (
    COLLECTIONS, INVOICES, _collect, _customer, _get, _pay, _refund,
)
from tests.integration.test_pos_e2e import live_settings  # noqa: F401
from tests.integration.test_sale_integrity import _order, _product, _sell, shop  # noqa: F401

pytestmark = pytest.mark.skipif(
    not (
        os.getenv("INTEGRATION_TEST") == "1"
        and os.getenv("MIGRATE_DATABASE_URL")
        and os.getenv("DATABASE_URL")
    ),
    reason="Set INTEGRATION_TEST=1, MIGRATE_DATABASE_URL and DATABASE_URL to run the ledger checks",
)

T = "/v1/tenant"
D = Decimal


async def _journals(db, tenant, *ref_types) -> list[dict]:
    """The journals of these kinds, oldest first: {account: debit less credit}."""
    rows = await db.fetch(
        """
        SELECT journal_id, reference_type, account_code, SUM(debit - credit) AS net
        FROM tenant_data.ledger_entries WHERE tenant_id = $1 AND reference_type = ANY($2::text[])
        GROUP BY journal_id, reference_type, account_code ORDER BY MIN(created_at), journal_id, account_code
        """, tenant, list(ref_types))
    found: dict = {}
    for row in rows:
        found.setdefault(row["journal_id"], {})[row["account_code"]] = row["net"]
    assert None not in found, "a line without a journal"
    return list(found.values())


async def _count(db, tenant) -> int:
    return await db.fetchval("SELECT count(*) FROM tenant_data.ledger_entries WHERE tenant_id = $1", tenant)


async def _check_books(db, tenant):
    """Every journal balances, per branch too, and the stored account balances follow the lines."""
    assert await db.fetch(
        "SELECT journal_id, branch_id FROM tenant_data.ledger_entries WHERE tenant_id = $1"
        " GROUP BY journal_id, branch_id HAVING SUM(debit) <> SUM(credit)", tenant) == []
    assert await db.fetch(
        """
        SELECT a.code FROM tenant_data.accounts a WHERE a.tenant_id = $1 AND a.current_balance <> COALESCE((
            SELECT SUM(debit - credit) FROM tenant_data.ledger_entries l
            WHERE l.tenant_id = a.tenant_id AND l.account_code = a.code), 0)
        """, tenant) == []


async def _balance(db, tenant, code) -> Decimal:
    return await db.fetchval(
        "SELECT current_balance FROM tenant_data.accounts WHERE tenant_id = $1 AND code = $2", tenant, code)


async def _owed(db, tenant) -> Decimal:
    """What customers owe, as the plan's "Shared rules" say."""
    return await db.fetchval(
        """
        SELECT (SELECT COALESCE(SUM(total_amount - amount_paid), 0) FROM tenant_data.invoices
                WHERE tenant_id = $1 AND status NOT IN ('draft', 'cancelled'))
             - (SELECT COALESCE(SUM(c.amount), 0) FROM tenant_data.customer_collections c WHERE c.tenant_id = $1)
             + (SELECT COALESCE(SUM(s.amount), 0) FROM tenant_data.invoice_settlements s
                WHERE s.tenant_id = $1 AND s.collection_id IS NOT NULL AND s.status = 'completed')
        """, tenant)


async def _issued(client, product, qty="2", discount="10", headers=None) -> str:
    """Two of 100 at 7.5% VAT, 10 off: VAT 14.25 after the discount (D44), total 204.25. The goods cost 50 each."""
    made = await client.post(INVOICES, headers=headers, json={
        "invoice_no": f"L-{uuid4().hex[:8]}", "discount": discount,
        "lines": [{"product_id": product, "description": "A", "qty": qty, "unit_price": "100",
                   "vat_rate_pct": "7.5"}]})
    assert made.status_code == 201, made.text
    done = await client.post(f"{INVOICES}/{made.json()['id']}/issue", headers=headers)
    assert done.status_code == 200, done.text
    return made.json()["id"]


SALE = {"1100": D("204.25"), "2200": D("-14.25"), "4000": D("-190"), "5000": D("100"), "1200": D("-100")}
#: The product starts with 1000 pieces at 50, which posts one journal of two lines (T2).
OPENING = {"1200": D("50000"), "3000": D("-50000")}


async def test_issue_and_cancel_of_an_invoice(shop):  # noqa: F811
    client, db, tenant = shop
    invoice = await _issued(client, await _product(client))

    assert await _journals(db, tenant, "sale") == [SALE]
    line = await db.fetchrow(
        "SELECT l.*, i.branch_id AS sold_at FROM tenant_data.ledger_entries l"
        " JOIN tenant_data.invoices i ON i.id = l.reference_id WHERE l.tenant_id = $1 LIMIT 1", tenant)
    assert line["entry_date"] == shop_today() and line["branch_id"] == line["sold_at"] and line["created_by"]

    assert (await client.post(f"{INVOICES}/{invoice}/cancel")).status_code == 200
    assert await _journals(db, tenant, "sale_cancel") == [{code: -net for code, net in SALE.items()}]
    await _check_books(db, tenant)
    assert {code: await _balance(db, tenant, code) for code in SALE} == {
        "1100": 0, "2200": 0, "4000": 0, "5000": 0, "1200": OPENING["1200"]}


async def test_a_draft_posts_nothing(shop):  # noqa: F811
    client, db, tenant = shop
    made = await client.post(INVOICES, json={
        "invoice_no": "DRAFT", "lines": [{"product_id": await _product(client), "description": "A", "qty": "1",
                                          "unit_price": "100"}]})
    assert (await client.post(f"{INVOICES}/{made.json()['id']}/cancel")).status_code == 200
    assert await _journals(db, tenant, "stock_opening") == [OPENING]
    assert await _count(db, tenant) == 2


async def test_return_and_refund(shop):  # noqa: F811
    client, db, tenant = shop
    product = await _product(client)
    invoice = await _issued(client, product)
    assert (await _pay(client, invoice, "204.25", payment_method="card")).status_code == 201
    assert await _journals(db, tenant, "payment") == [{"1003": D("204.25"), "1100": D("-204.25")}]

    body = {"invoice_id": invoice, "reason": "x", "items": [{"product_id": product, "qty": "1"}],
            "request_id": str(uuid4()), "refund": {"payment_method": "cash", "request_id": str(uuid4())}}
    for _ in range(2):
        assert (await client.post(f"{INVOICES}/returns", json=body)).status_code == 201

    # Half of everything: 100 less 5 discount, 7.13 VAT, 50 of cost.
    assert await _journals(db, tenant, "credit_note") == [
        {"1100": D("-102.13"), "2200": D("7.13"), "4000": D("95"), "5000": D("-50"), "1200": D("50")}]
    assert await _journals(db, tenant, "refund") == [{"1100": D("102.13"), "1000": D("-102.13")}]
    await _check_books(db, tenant)
    assert await _balance(db, tenant, "1100") == await _owed(db, tenant) == 0


@pytest.mark.parametrize("method, code", [("cash", "1000"), ("bank", "1001"), ("rocket", "1002"), ("card", "1003")])
async def test_a_payment_goes_to_its_account_once(shop, method, code):  # noqa: F811
    client, db, tenant = shop
    invoice = await _issued(client, await _product(client))
    request = str(uuid4())
    for _ in range(2):
        assert (await _pay(client, invoice, "40", request, payment_method=method)).status_code == 201
    assert (await _pay(client, invoice, "500")).status_code == 400
    assert await _journals(db, tenant, "payment") == [{code: D("40"), "1100": D("-40")}]


async def test_a_collection_posts_once(shop):  # noqa: F811
    client, db, tenant = shop
    invoice, rahim = await _issued(client, await _product(client)), await _customer(client, "RAHIM")
    request = str(uuid4())
    for _ in range(2):
        assert (await _collect(client, rahim, invoice, "100", request)).status_code == 201
    assert await _journals(db, tenant, "collection") == [{"1002": D("100"), "1100": D("-100")}]
    await _check_books(db, tenant)


async def test_a_till_sale_posts_on_its_own_day_and_a_replay_adds_nothing(shop):  # noqa: F811
    client, db, tenant = shop
    sold_on = shop_today() - timedelta(days=3)
    order = _order(await _product(client), qty=2, paid="100") | {
        "paymentMethod": "bkash", "createdAt": f"{sold_on.isoformat()}T23:30:00", "discount": "10"}
    # 179.80 at 7.5% is 13.485, rounded by the till to 13.48.
    order["total"] = "183.28"
    await _sell(client, db, order)

    assert await _journals(db, tenant, "sale") == [
        {"1100": D("183.28"), "2200": D("-13.48"), "4000": D("-169.80"), "5000": D("100"), "1200": D("-100")}]
    assert await _journals(db, tenant, "payment") == [{"1002": D("100"), "1100": D("-100")}]
    assert await db.fetchval(
        "SELECT array_agg(DISTINCT entry_date) FROM tenant_data.ledger_entries"
        " WHERE tenant_id = $1 AND reference_type <> 'stock_opening'", tenant
    ) == [sold_on]
    await _check_books(db, tenant)

    before = await _count(db, tenant)
    await _sell(client, db, order)
    assert await _count(db, tenant) == before


@pytest.mark.parametrize("total", ["96.65", "96.63"])
async def test_a_till_total_that_is_a_paisa_off_still_balances(shop, total):  # noqa: F811
    client, db, tenant = shop
    product = await _product(client)
    sale = await _sell(client, db, _order(product, total=total))
    [journal] = await _journals(db, tenant, "sale")
    assert (journal["1100"], journal["2200"], journal["4000"]) == (D(total), D("-6.74"), D("6.74") - D(total))

    back = await client.post(f"{INVOICES}/returns", json={
        "invoice_id": str(sale["id"]), "reason": "x", "items": [{"product_id": product, "qty": "1"}]})
    assert back.status_code == 201, back.text
    await _check_books(db, tenant)
    assert [await _balance(db, tenant, code) for code in ("1100", "2200", "4000", "5000")] == [0] * 4


async def test_a_rejected_till_order_posts_nothing(shop):  # noqa: F811
    client, db, tenant = shop
    product = await _product(client)
    good, short = _order(product), _order(product, qty=5000)

    answer = (await client.post(f"{T}/pos/offline-punch", json=[short, good])).json()

    assert (answer["synced_local_ids"], len(answer["rejected"])) == ([good["id"]], 1)
    assert len(await _journals(db, tenant, "sale", "payment")) == 1


async def test_without_the_accounts_a_sale_is_refused_whole(shop):  # noqa: F811
    client, db, tenant = shop
    product = await _product(client)
    await db.execute("DELETE FROM tenant_data.accounts WHERE tenant_id = $1 AND code = '2200'", tenant)

    answer = (await client.post(f"{T}/pos/offline-punch", json=[_order(product)])).json()
    assert answer["status"] == "failed"
    with pytest.raises(LedgerError, match="2200"):
        await _issued(client, product)

    assert await _journals(db, tenant, "stock_opening") == [OPENING]
    assert await _count(db, tenant) == 2
    assert await db.fetchval(
        "SELECT count(*) FROM tenant_data.invoices WHERE tenant_id = $1 AND status <> 'draft'", tenant) == 0
    assert await db.fetchval("SELECT stock_quantity FROM tenant_data.products WHERE id = $1", UUID(product)) == 1000


async def test_money_taken_at_another_branch(shop):  # noqa: F811
    client, db, tenant = shop
    invoice, rahim = await _issued(client, await _product(client)), await _customer(client, "RAHIM")
    main = await db.fetchval("SELECT id FROM tenant_data.branches WHERE tenant_id = $1 AND is_main", tenant)
    second = (await client.post(f"{T}/branches", json={"name": "Second", "code": "B2"})).json()["id"]
    there = {"X-Shopper-Branch": second}

    paid = await client.post(f"{INVOICES}/{invoice}/payments", headers=there, json={
        "amount": "50", "payment_method": "cash", "request_id": str(uuid4())})
    assert paid.status_code == 201, paid.text
    collected = await client.post(COLLECTIONS, headers=there, json={
        "customer_id": rahim, "invoice_id": invoice, "amount": "20", "payment_method": "cash",
        "request_id": str(uuid4())})
    assert collected.status_code == 201, collected.text

    rows = await db.fetch(
        "SELECT branch_id, account_code, SUM(debit - credit) AS net FROM tenant_data.ledger_entries"
        " WHERE tenant_id = $1 AND reference_type IN ('payment', 'collection') GROUP BY 1, 2", tenant)
    assert {(r["branch_id"], r["account_code"]): r["net"] for r in rows} == {
        (UUID(second), "1000"): 70, (UUID(second), "1900"): -70, (main, "1100"): -70, (main, "1900"): 70}
    await _check_books(db, tenant)
    assert await _balance(db, tenant, "1900") == 0


class _Gateway:
    async def verify_ipn(self, data, settings, tenant_settings):
        return {**data, "val_id": f"val-{data['tran_id']}"}

    def ipn_payment_status(self, data):
        return "completed"


@pytest.fixture
def gateway(shop, monkeypatch):  # noqa: F811
    """Make a pending gateway payment and complete it. Returns its id."""
    client, db, tenant = shop
    monkeypatch.setattr(payments, "get_gateway", lambda gateway, settings: _Gateway())
    subdomain = client.base_url.host.split(".")[0]

    async def complete(invoice, amount, currency="BDT", times=1) -> str:
        order = uuid4().hex
        payment = await db.fetchval(
            "INSERT INTO tenant_data.payments (tenant_id, gateway, amount, currency, status, order_id, invoice_id)"
            " VALUES ($1, 'sslcommerz', $2, $3, 'pending', $4, $5) RETURNING id",
            tenant, D(amount), currency, order, invoice and UUID(invoice))
        for _ in range(times):
            answer = await client.post(
                f"{T}/payments/ipn/sslcommerz", params={"tenant": subdomain},
                json={"tran_id": order, "amount": amount, "currency": currency})
            assert answer.status_code == 200, answer.text
        return str(payment)

    return complete


async def _gateway_refund(client, payment, amount):
    done = await client.post(f"{T}/payments/{payment}/refunds", json={"amount": amount})
    assert done.status_code == 201, done.text


async def test_a_gateway_payment_and_its_refund(shop, gateway):  # noqa: F811
    client, db, tenant = shop
    invoice = await _issued(client, await _product(client))

    payment = await gateway(invoice, "204.25", times=2)
    await _gateway_refund(client, payment, "5")

    assert await _journals(db, tenant, "gateway_payment") == [{"1003": D("204.25"), "1100": D("-204.25")}]
    assert await _journals(db, tenant, "gateway_refund") == [{"1003": D("-5"), "1100": D("5")}]
    await _check_books(db, tenant)
    assert await _balance(db, tenant, "1100") == await _owed(db, tenant) == 5


@pytest.mark.parametrize("cancelled", [True, False])
async def test_gateway_money_without_a_live_invoice_is_an_advance(shop, gateway, cancelled):  # noqa: F811
    client, db, tenant = shop
    invoice = None
    if cancelled:
        invoice = await _issued(client, await _product(client))
        assert (await client.post(f"{INVOICES}/{invoice}/cancel")).status_code == 200

    payment = await gateway(invoice, "205")
    assert await _journals(db, tenant, "gateway_payment") == [{"1003": D("205"), "2300": D("-205")}]
    await _gateway_refund(client, payment, "205")

    assert await _journals(db, tenant, "gateway_refund") == [{"1003": D("-205"), "2300": D("205")}]
    await _check_books(db, tenant)
    assert [await _balance(db, tenant, code) for code in ("1003", "1100", "2300")] == [0, 0, 0]


async def test_foreign_money_is_refused_and_never_posted(shop, gateway):  # noqa: F811
    client, db, tenant = shop
    refused = await client.post(f"{T}/payments", json={"gateway": "sslcommerz", "amount": "10", "currency": "USD"})
    assert refused.status_code == 400, refused.text

    # One started before the rule can still complete and be refunded.
    payment = await gateway(None, "10", currency="USD")
    await _gateway_refund(client, payment, "10")
    assert await _count(db, tenant) == 0


async def test_receivables_equal_what_customers_owe_after_a_mixed_run(shop, gateway):  # noqa: F811
    client, db, tenant = shop
    product, rahim = await _product(client), await _customer(client, "RAHIM")

    async def level():
        await _check_books(db, tenant)
        assert await _balance(db, tenant, "1100") == await _owed(db, tenant)

    till = await _sell(client, db, _order(product, qty=3, paid="100"))
    first, second, third = [await _issued(client, product) for _ in range(3)]
    await _collect(client, rahim, str(till["id"]), "50")
    await _pay(client, first, "204.25")
    await level()

    # An old collection: made without an invoice, its cash posted when it was taken.
    old = await db.fetchval(
        "INSERT INTO tenant_data.customer_collections (tenant_id, customer_id, amount, payment_method)"
        " VALUES ($1, $2, 120, 'cash') RETURNING id", tenant, UUID(rahim))
    await db.execute(
        "INSERT INTO tenant_data.ledger_entries (tenant_id, account_code, debit, credit, reference_type, reference_id)"
        " VALUES ($1, '1000', 120, 0, 'collection', $2), ($1, '1100', 0, 120, 'collection', $2)", tenant, old)
    await level()
    before = await _count(db, tenant)
    applied = await client.post(f"{COLLECTIONS}/{old}/apply", json={
        "invoice_id": second, "amount": "120", "request_id": str(uuid4())})
    assert applied.status_code == 200, applied.text
    assert await _count(db, tenant) == before, "its cash was posted when it was collected"
    await level()

    # The customer pays online what was paid at the counter meanwhile: the shop owes it back.
    late = await gateway(first, "204.25")
    assert await _balance(db, tenant, "1100") == await _owed(db, tenant)
    await _gateway_refund(client, late, "100")
    assert (await _refund(client, first, "104.25")).status_code == 201
    back = await client.post(f"{INVOICES}/returns", json={
        "invoice_id": first, "reason": "x", "items": [{"product_id": product, "qty": "1"}]})
    assert back.status_code == 201, back.text
    assert D((await _get(client, first))["refund_due"]) == D("102.13")
    assert (await client.post(f"{INVOICES}/{third}/cancel")).status_code == 200
    await level()

    assert await _balance(db, tenant, "2200") == -await db.fetchval(
        "SELECT SUM(vat_amount) FROM tenant_data.vat_sales_register_lines WHERE tenant_id = $1", tenant)
