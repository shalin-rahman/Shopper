"""A stock change, a return or a money entry that is sent again counts once, on the scratch database."""

from __future__ import annotations

import asyncio
import os
from decimal import Decimal
from uuid import UUID, uuid4

import pytest

from tests.integration.seed import drop_tenant, seed_demo
from tests.integration.test_invoice_money import INVOICES, _get, _invoice, _pay
from tests.integration.test_pos_e2e import _migrate_dsn, live_settings  # noqa: F401
from tests.integration.test_sale_integrity import _product, shop  # noqa: F401

pytestmark = pytest.mark.skipif(
    not (
        os.getenv("INTEGRATION_TEST") == "1"
        and os.getenv("MIGRATE_DATABASE_URL")
        and os.getenv("DATABASE_URL")
    ),
    reason="Set INTEGRATION_TEST=1, MIGRATE_DATABASE_URL and DATABASE_URL to run the repeated request checks",
)

STOCK = "/v1/tenant/inventory"
RETURNS = f"{INVOICES}/returns"
USED = "This request id was already used for something else"
ROUTES = ["adjust", "receive", "transfer"]


async def _branch(client, code) -> str:
    made = await client.post("/v1/tenant/branches", json={"name": code, "code": code})
    assert made.status_code == 201, made.text
    return made.json()["id"]


async def _body(client, route, **extra) -> dict:
    """A change of 3 pieces of product A."""
    body = {"sku": "A", "qty": "3", **extra}
    return {**body, "to_branch_id": await _branch(client, "B2")} if route == "transfer" else body


async def _movements(db, tenant_id) -> list:
    """Stock changes made by hand, without the opening stock of the products."""
    return await db.fetch(
        "SELECT * FROM tenant_data.stock_transactions WHERE tenant_id = $1"
        " AND (reference_type = 'transfer' OR reason_code IN ('damage', 'expired', 'receive', 'gift_in'))",
        tenant_id)


async def _stock(db, product_id) -> Decimal:
    """At the main branch."""
    return await db.fetchval(
        "SELECT l.quantity FROM tenant_data.stock_levels l JOIN tenant_data.branches b ON b.id = l.branch_id"
        " WHERE l.product_id = $1 AND b.is_main", UUID(product_id))


def _refused(answer) -> None:
    assert (answer.status_code, answer.json()["detail"]) == (409, USED)


@pytest.mark.parametrize("route", ROUTES)
@pytest.mark.parametrize("at_once", [False, True])
async def test_a_repeated_stock_change_counts_once(shop, route, at_once):  # noqa: F811
    client, db, tenant_id = shop
    product = await _product(client)
    body = await _body(client, route, request_id=str(uuid4()))

    def send():
        return client.post(f"{STOCK}/{route}", json=body)

    answers = await asyncio.gather(send(), send()) if at_once else [await send(), await send()]

    assert [a.status_code for a in answers] == [201, 201], answers[-1].text
    assert answers[0].json() == answers[1].json()
    rows = await _movements(db, tenant_id)
    assert len(rows) == (2 if route == "transfer" else 1)
    # Of a transfer's two rows, only the one whose id is returned carries the request id.
    assert [str(r["id"]) for r in rows if r["request_id"]] == [answers[0].json()["id"]]
    assert await _stock(db, product) == (1003 if route == "receive" else 997)


@pytest.mark.parametrize("route", ROUTES)
async def test_without_an_id_each_stock_change_counts(shop, route):  # noqa: F811
    client, db, _ = shop
    product = await _product(client)
    body = await _body(client, route)
    for _ in range(2):
        assert (await client.post(f"{STOCK}/{route}", json=body)).status_code == 201
    assert await _stock(db, product) == (1006 if route == "receive" else 994)


@pytest.mark.parametrize("route", ROUTES)
async def test_an_id_used_for_another_stock_change_is_refused(shop, route):  # noqa: F811
    client, db, tenant_id = shop
    await _product(client)
    await _product(client, "B")
    third = await _branch(client, "B3")
    body = await _body(client, route, request_id=str(uuid4()))
    assert (await client.post(f"{STOCK}/{route}", json=body)).status_code == 201
    before = len(await _movements(db, tenant_id))

    others = [{"qty": "4"}, {"sku": "B"}]
    if route == "transfer":
        others += [{"to_branch_id": third}, {"from_branch_id": third}]
    else:
        others.append({"type": "expired" if route == "adjust" else "gift_in"})
        _refused(await client.post(f"{STOCK}/{route}", json=body, headers={"X-Shopper-Branch": third}))
    for other in others:
        _refused(await client.post(f"{STOCK}/{route}", json={**body, **other}))
    # The same id on another stock route.
    elsewhere = "receive" if route == "adjust" else "adjust"
    _refused(await client.post(f"{STOCK}/{elsewhere}", json={"sku": "A", "qty": "3", "request_id": body["request_id"]}))
    assert len(await _movements(db, tenant_id)) == before


async def test_one_id_for_two_products_at_once_is_a_conflict(shop):  # noqa: F811
    client, db, tenant_id = shop
    await _product(client)
    await _product(client, "B")
    request = str(uuid4())
    answers = await asyncio.gather(*(
        client.post(f"{STOCK}/adjust", json={"sku": sku, "qty": "3", "request_id": request}) for sku in "AB"))
    assert sorted(a.status_code for a in answers) == [201, 409]
    _refused(max(answers, key=lambda a: a.status_code))
    assert len(await _movements(db, tenant_id)) == 1


async def test_a_repeat_is_answered_after_the_product_is_switched_off(shop):  # noqa: F811
    client, db, _ = shop
    product = await _product(client)
    body = {"sku": "A", "qty": "3", "request_id": str(uuid4())}
    first = await client.post(f"{STOCK}/adjust", json=body)
    await db.execute("UPDATE tenant_data.products SET is_active = false WHERE id = $1", UUID(product))

    again = await client.post(f"{STOCK}/adjust", json=body)
    assert (again.status_code, again.json()) == (201, first.json())
    new = await client.post(f"{STOCK}/adjust", json={**body, "request_id": str(uuid4())})
    assert new.status_code == 404


async def test_another_shop_may_use_the_same_id(shop):  # noqa: F811
    client, db, tenant_id = shop
    request = uuid4()
    other = await seed_demo(_migrate_dsn())
    try:
        product = await db.fetchval(
            "INSERT INTO tenant_data.products (tenant_id, sku, name_en, name_bn, sell_price)"
            " VALUES ($1, 'A', 'A', 'A', 1) RETURNING id", other["tenant_id"])
        await db.execute(
            "INSERT INTO tenant_data.stock_transactions"
            " (tenant_id, branch_id, product_id, transaction_type, quantity, request_id)"
            " VALUES ($1, $2, $3, 'in', 3, $4)", other["tenant_id"], other["branch_id"], product, request)

        await _product(client)
        made = await client.post(f"{STOCK}/adjust", json={"sku": "A", "qty": "3", "request_id": str(request)})
        assert made.status_code == 201, made.text
        assert len(await _movements(db, tenant_id)) == 1
    finally:
        await drop_tenant(_migrate_dsn(), other["tenant_id"])


def _back(invoice, product, request=None, qty="1", refund=None) -> dict:
    return {
        "invoice_id": invoice["id"], "reason": "x", "items": [{"product_id": product, "qty": qty}],
        **({"request_id": request} if request else {}),
        **({"refund": {"payment_method": "cash", "request_id": refund}} if refund else {}),
    }


async def _notes(db, tenant_id) -> int:
    return await db.fetchval("SELECT count(*) FROM tenant_data.credit_notes WHERE tenant_id = $1", tenant_id)


@pytest.mark.parametrize("at_once", [False, True])
async def test_a_repeated_return_counts_once(shop, at_once):  # noqa: F811
    client, db, tenant_id = shop
    product = await _product(client)
    invoice = await _invoice(client, product, qty="3")
    body = _back(invoice, product, str(uuid4()))

    def send():
        return client.post(RETURNS, json=body)

    answers = await asyncio.gather(send(), send()) if at_once else [await send(), await send()]

    assert [a.status_code for a in answers] == [201, 201], answers[-1].text
    assert answers[0].json() == answers[1].json()
    assert await _notes(db, tenant_id) == 1
    assert await _stock(db, product) == 998
    assert Decimal((await _get(client, invoice["id"]))["balance_due"]) == 200


async def test_a_return_id_used_for_something_else_is_refused(shop):  # noqa: F811
    client, db, tenant_id = shop
    a, b = await _product(client), await _product(client, "B")
    invoice, other = await _invoice(client, a, qty="3"), await _invoice(client, b, qty="3")
    request = str(uuid4())
    assert (await client.post(RETURNS, json=_back(invoice, a, request))).status_code == 201

    _refused(await client.post(RETURNS, json=_back(invoice, a, request, qty="2")))
    _refused(await client.post(RETURNS, json=_back(invoice, b, request)))
    _refused(await client.post(RETURNS, json=_back(other, b, request)))
    assert await _notes(db, tenant_id) == 1

    # Two invoices, one id, at the same moment.
    request = str(uuid4())
    answers = await asyncio.gather(
        client.post(RETURNS, json=_back(invoice, a, request)), client.post(RETURNS, json=_back(other, b, request)))
    assert sorted(x.status_code for x in answers) == [201, 409]
    assert await _notes(db, tenant_id) == 2


async def test_without_an_id_each_return_counts(shop):  # noqa: F811
    client, db, tenant_id = shop
    product = await _product(client)
    invoice = await _invoice(client, product, qty="3")
    for _ in range(2):
        assert (await client.post(RETURNS, json=_back(invoice, product))).status_code == 201
    assert await _notes(db, tenant_id) == 2


async def test_both_ids_of_a_return_must_name_the_same_credit_note(shop):  # noqa: F811
    client, db, tenant_id = shop
    product = await _product(client)
    invoice = await _invoice(client, product, qty="3")
    await _pay(client, invoice["id"], "300")
    request, refund = str(uuid4()), str(uuid4())
    first = await client.post(RETURNS, json=_back(invoice, product, request, refund=refund))
    again = await client.post(RETURNS, json=_back(invoice, product, request, refund=refund))
    assert (first.status_code, again.status_code) == (201, 201)
    assert first.json() == again.json()

    second, second_refund = str(uuid4()), str(uuid4())
    made = await client.post(RETURNS, json=_back(invoice, product, second, refund=second_refund))
    assert made.status_code == 201, made.text
    for ids in [(request, second_refund), (second, refund), (str(uuid4()), refund), (request, str(uuid4()))]:
        _refused(await client.post(RETURNS, json=_back(invoice, product, ids[0], refund=ids[1])))
    assert await _notes(db, tenant_id) == 2
    assert await db.fetchval(
        "SELECT count(*) FROM tenant_data.invoice_refunds WHERE tenant_id = $1", tenant_id) == 2


async def test_a_repeat_that_adds_a_refund_does_not_pretend_to_pay_it(shop):  # noqa: F811
    client, _, _ = shop
    product = await _product(client)
    paid, unpaid = await _invoice(client, product, qty="3"), await _invoice(client, product, qty="3")
    await _pay(client, paid["id"], "300")
    request = str(uuid4())
    assert (await client.post(RETURNS, json=_back(paid, product, request))).status_code == 201
    _refused(await client.post(RETURNS, json=_back(paid, product, request, refund=str(uuid4()))))

    # Nothing was paid, so the first answer made no refund row either.
    body = _back(unpaid, product, str(uuid4()), refund=str(uuid4()))
    answers = [await client.post(RETURNS, json=body) for _ in range(2)]
    assert [a.status_code for a in answers] == [201, 201]
    assert answers[0].json() == answers[1].json()


# Expenses, supplier payments, supplier returns and account transfers (S12).

T = "/v1/tenant"
MONEY = {
    "expense": (f"{T}/expenses", "expenses"),
    "payment": (f"{T}/procurement/payments", "supplier_payments"),
    "return": (f"{T}/suppliers/returns", "debit_notes"),
    "transfer": (f"{T}/accounts/transfer", "account_transfers"),
}


async def _made(client, path, body) -> dict:
    made = await client.post(f"{T}{path}", json=body)
    assert made.status_code in (200, 201), made.text
    return made.json()


async def _category(db, tenant_id, name="Rent") -> str:
    return str(await db.fetchval(
        "INSERT INTO tenant_data.expense_categories (tenant_id, name_en, name_bn) VALUES ($1, $2, $2) RETURNING id",
        tenant_id, name))


async def _supplier(client, code="S1") -> str:
    return (await _made(client, "/suppliers", {"code": code, "name_en": code}))["id"]


async def _received_po(client, supplier, *products) -> str:
    """10 pieces of each product at 50."""
    po = await _made(client, "/procurement/po", {
        "supplier_id": supplier, "po_no": f"PO-{uuid4().hex[:8]}",
        "lines": [{"product_id": p, "qty": "10", "unit_cost": "50"} for p in products]})
    await _made(client, f"/procurement/po/{po['id']}/receive", {})
    return po["id"]


async def _money(shop, kind) -> tuple[dict, list[dict]]:  # noqa: F811
    """A body without a request id, and changes that each make it another request."""
    client, db, tenant_id = shop
    if kind == "expense":
        return ({"category_id": await _category(db, tenant_id), "amount": "100", "description": "x"},
                [{"amount": "100.01"}, {"category_id": await _category(db, tenant_id, "Tea")}])
    if kind == "transfer":
        await db.execute("SELECT tenant_data.provision_system_accounts($1)", tenant_id)
        return ({"from_account_code": "1000", "to_account_code": "1001", "amount": "100"},
                [{"amount": "99"}, {"to_account_code": "1002"}, {"from_account_code": "1002"},
                 {"from_account_code": "1001", "to_account_code": "1000"}])
    supplier, a, b = await _supplier(client), await _product(client), await _product(client, "B")
    po, other_po = await _received_po(client, supplier, a, b), await _received_po(client, supplier, a, b)
    if kind == "payment":
        # The two products of the order cost 1,000 together, so this clears it.
        return ({"supplier_id": supplier, "po_id": po, "payment_no": "SP-1", "amount": "1000",
                 "payment_method": "cash", "ref_no": "R1"},
                [{"amount": "999"}, {"supplier_id": await _supplier(client, "S2")}, {"po_id": other_po},
                 {"po_id": None}, {"payment_method": "bank"}, {"payment_no": "SP-2"}, {"ref_no": "R2"}])
    # Everything the order brought of A, so a repeat finds nothing left to return.
    return ({"po_id": po, "reason": "x", "items": [{"product_id": a, "qty": "10"}]},
            [{"po_id": other_po}, {"items": [{"product_id": a, "qty": "9"}]},
             {"items": [{"product_id": b, "qty": "10"}]},
             {"items": [{"product_id": a, "qty": "10"}, {"product_id": b, "qty": "1"}]}])


async def _rows(db, tenant_id, kind) -> int:
    return await db.fetchval(f"SELECT count(*) FROM tenant_data.{MONEY[kind][1]} WHERE tenant_id = $1", tenant_id)


async def _side_effects(db, tenant_id) -> tuple:
    """Journals of these entries, account balances, what the orders still owe, and stock."""
    return tuple([
        await db.fetchval(
            "SELECT count(DISTINCT journal_id) FROM tenant_data.ledger_entries WHERE tenant_id = $1"
            " AND reference_type IN ('expense', 'transfer', 'supplier_payment', 'purchase_return')", tenant_id),
        await db.fetchval(
            "SELECT string_agg(code || current_balance, ',' ORDER BY code) FROM tenant_data.accounts"
            " WHERE tenant_id = $1", tenant_id),
        await db.fetchval(
            "SELECT string_agg(concat(amount_paid, '/', balance_due), ',' ORDER BY po_no)"
            " FROM tenant_data.purchase_orders WHERE tenant_id = $1", tenant_id),
        await db.fetchval("SELECT sum(quantity) FROM tenant_data.stock_levels WHERE tenant_id = $1", tenant_id),
        await db.fetchval("SELECT count(*) FROM tenant_data.stock_transactions WHERE tenant_id = $1", tenant_id),
    ])


@pytest.mark.parametrize("kind", MONEY)
@pytest.mark.parametrize("at_once", [False, True])
async def test_a_repeated_money_entry_counts_once(shop, kind, at_once):  # noqa: F811
    client, db, tenant_id = shop
    body, _ = await _money(shop, kind)
    body["request_id"] = str(uuid4())
    path = MONEY[kind][0]

    if at_once:
        answers = await asyncio.gather(*(client.post(path, json=body) for _ in range(3)))
        after_first = None
    else:
        answers = [await client.post(path, json=body)]
        after_first = await _side_effects(db, tenant_id)
        answers.append(await client.post(path, json=body))

    assert {a.status_code for a in answers} == {201}, [a.text for a in answers]
    assert all(a.json() == answers[0].json() for a in answers)
    assert await _rows(db, tenant_id, kind) == 1
    after = await _side_effects(db, tenant_id)
    assert after_first in (None, after)
    assert after[0] == 1


async def test_a_payment_without_an_order_sent_twice_at_once_counts_once(shop):  # noqa: F811
    # No order row to wait on: both meet the unique payment number as well as the unique request id.
    client, db, tenant_id = shop
    body, _ = await _money(shop, "payment")
    body |= {"po_id": None, "request_id": str(uuid4())}
    answers = await asyncio.gather(*(client.post(MONEY["payment"][0], json=body) for _ in range(3)))
    assert {a.status_code for a in answers} == {201}, [a.text for a in answers]
    assert len({a.json()["id"] for a in answers}) == 1
    assert await _rows(db, tenant_id, "payment") == 1


@pytest.mark.parametrize("kind", MONEY)
async def test_without_an_id_each_money_entry_counts(shop, kind):  # noqa: F811
    client, db, tenant_id = shop
    body, _ = await _money(shop, kind)
    if kind == "return":
        body["items"][0]["qty"] = "3"
    for n in range(2):
        if kind == "payment":
            body |= {"amount": "300", "payment_no": f"SP-{n}"}
        assert (await client.post(MONEY[kind][0], json=body)).status_code == 201
    assert await _rows(db, tenant_id, kind) == 2


@pytest.mark.parametrize("kind", MONEY)
async def test_an_id_used_for_another_money_entry_is_refused(shop, kind):  # noqa: F811
    client, db, tenant_id = shop
    body, changes = await _money(shop, kind)
    body["request_id"] = str(uuid4())
    path = MONEY[kind][0]
    assert (await client.post(path, json=body)).status_code == 201
    before = await _side_effects(db, tenant_id)

    for change in changes:
        _refused(await client.post(path, json={**body, **change}))
    if kind == "return":
        branch = await _branch(client, "B2")
        _refused(await client.post(path, json=body, headers={"X-Shopper-Branch": branch}))
    assert await _rows(db, tenant_id, kind) == 1
    assert await _side_effects(db, tenant_id) == before


@pytest.mark.parametrize("kind", MONEY)
async def test_one_id_for_two_money_entries_at_once_is_a_conflict(shop, kind):  # noqa: F811
    client, db, tenant_id = shop
    body, changes = await _money(shop, kind)
    body["request_id"] = str(uuid4())
    other = {**body, **changes[2 if kind == "payment" else 0]}
    if kind == "payment":
        other["payment_no"] = "SP-2"
    answers = await asyncio.gather(*(client.post(MONEY[kind][0], json=b) for b in (body, other)))
    assert sorted(a.status_code for a in answers) == [201, 409], [a.text for a in answers]
    _refused(max(answers, key=lambda a: a.status_code))
    assert await _rows(db, tenant_id, kind) == 1


@pytest.mark.parametrize("with_id", [False, True])
async def test_a_payment_number_already_taken_keeps_its_own_message(shop, with_id):  # noqa: F811
    client, db, tenant_id = shop
    body, _ = await _money(shop, "payment")
    body["amount"] = "300"
    for expected in (201, 409):
        answer = await client.post(
            MONEY["payment"][0], json={**body, **({"request_id": str(uuid4())} if with_id else {})})
        assert answer.status_code == expected
    assert answer.json()["detail"] == "Supplier payment number already exists"
    assert await _rows(db, tenant_id, "payment") == 1


async def test_changed_free_text_is_still_the_same_request(shop):  # noqa: F811
    client, db, tenant_id = shop
    for kind, text in (("expense", "description"), ("transfer", "description"), ("return", "reason")):
        body, _ = await _money(shop, kind)
        body["request_id"] = str(uuid4())
        first = await client.post(MONEY[kind][0], json=body)
        again = await client.post(MONEY[kind][0], json={**body, text: "other"})
        assert (first.status_code, again.status_code) == (201, 201)
        assert first.json() == again.json()
        assert await _rows(db, tenant_id, kind) == 1


async def test_another_shop_may_use_the_same_money_id(shop):  # noqa: F811
    client, db, tenant_id = shop
    request = uuid4()
    other = await seed_demo(_migrate_dsn())
    try:
        tid = other["tenant_id"]
        await db.execute("SELECT tenant_data.provision_system_accounts($1)", tid)
        supplier = await db.fetchval(
            "INSERT INTO tenant_data.suppliers (tenant_id, code, name_en, name_bn)"
            " VALUES ($1, 'S', 'S', 'S') RETURNING id", tid)
        await db.execute(
            "INSERT INTO tenant_data.expenses (tenant_id, category_id, amount, request_id) VALUES ($1, $2, 1, $3)",
            tid, UUID(await _category(db, tid)), request)
        await db.execute(
            "INSERT INTO tenant_data.supplier_payments"
            " (tenant_id, supplier_id, payment_no, amount, payment_method, request_id)"
            " VALUES ($1, $2, 'P', 1, 'cash', $3)", tid, supplier, request)
        await db.execute(
            "INSERT INTO tenant_data.debit_notes (tenant_id, supplier_id, note_no, adjustment_amount_taxable,"
            " adjustment_amount_vat, total_adjustment, request_id) VALUES ($1, $2, 'D', 1, 0, 1, $3)",
            tid, supplier, request)
        await db.execute(
            "INSERT INTO tenant_data.account_transfers (tenant_id, from_account_id, to_account_id, amount, request_id)"
            " SELECT $1, a.id, b.id, 1, $2 FROM tenant_data.accounts a, tenant_data.accounts b"
            " WHERE a.tenant_id = $1 AND b.tenant_id = $1 AND a.code = '1000' AND b.code = '1001'", tid, request)

        for kind in ("expense", "transfer", "payment"):
            body, _ = await _money(shop, kind)
            made = await client.post(MONEY[kind][0], json={**body, "request_id": str(request)})
            assert made.status_code == 201, made.text
        # The payment above already made the supplier and the products.
        product = await db.fetchval(
            "SELECT id FROM tenant_data.products WHERE tenant_id = $1 AND sku = 'A'", tenant_id)
        made = await client.post(MONEY["return"][0], json={
            "po_id": body["po_id"], "reason": "x", "items": [{"product_id": str(product), "qty": "1"}],
            "request_id": str(request)})
        assert made.status_code == 201, made.text
    finally:
        await drop_tenant(_migrate_dsn(), other["tenant_id"])
