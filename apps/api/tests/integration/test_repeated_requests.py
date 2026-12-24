"""A stock change or a return that is sent again counts once, on the scratch database."""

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
