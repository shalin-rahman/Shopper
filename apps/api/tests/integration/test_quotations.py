"""Quotations: an offer moves nothing until it becomes one draft sale (D55)."""
from __future__ import annotations

import asyncio
import os
from decimal import Decimal
from uuid import UUID, uuid4

import pytest

from tests.integration.seed import drop_tenant, seed_demo
from tests.integration.test_pos_e2e import _migrate_dsn, live_settings  # noqa: F401
from tests.integration.test_sale_integrity import _product, shop  # noqa: F401

pytestmark = pytest.mark.skipif(
    not (
        os.getenv("INTEGRATION_TEST") == "1"
        and os.getenv("MIGRATE_DATABASE_URL")
        and os.getenv("DATABASE_URL")
    ),
    reason="Set INTEGRATION_TEST=1, MIGRATE_DATABASE_URL and DATABASE_URL to run the quotation checks",
)

T = "/v1/tenant"
Q = f"{T}/quotations"


def _body(product_id, **changes) -> dict:
    return {"request_id": str(uuid4()), "discount": "10",
            "lines": [{"product_id": product_id, "description": "A", "qty": "3", "unit_price": "89.90", "vat_rate_pct": "7.5"}], **changes}


async def _quote(client, body) -> dict:
    made = await client.post(Q, json=body)
    assert made.status_code == 201, made.text
    return made.json()


async def _standing(db, tenant_id) -> list:
    """Everything a sale would change."""
    return [
        await db.fetchval(f"SELECT {what} FROM tenant_data.{table} WHERE tenant_id = $1", tenant_id)
        for what, table in (
            ("sum(quantity)", "stock_levels"), ("count(*)", "stock_transactions"), ("count(*)", "ledger_entries"),
            ("count(*)", "invoices"),
        )
    ]


@pytest.mark.asyncio
async def test_a_quotation_moves_nothing_and_becomes_one_draft(shop):  # noqa: F811
    client, db, tenant_id = shop
    product = await _product(client)
    before = await _standing(db, tenant_id)
    body = _body(product)

    quote = await _quote(client, body)
    assert quote["quotation_no"].startswith("QT-")
    assert Decimal(quote["subtotal"]) == Decimal("269.70")
    assert (await _quote(client, body))["id"] == quote["id"]
    assert await _standing(db, tenant_id) == before

    # Later prices do not change what was offered.
    await client.patch(f"{T}/products/{product}", json={"sell_price": "120"})
    url = f"{Q}/{quote['id']}/invoice"
    both = await asyncio.gather(client.post(url, json={}), client.post(url, json={}))
    assert [answer.status_code for answer in both] == [200, 200], [answer.text for answer in both]
    first, again = (answer.json() for answer in both)
    assert first["invoice_id"] == again["invoice_id"]
    assert first["invoice_status"] == "draft"
    invoice = (await client.get(f"{T}/invoices/{first['invoice_id']}")).json()
    for name in ("total_amount", "total_vat"):
        assert Decimal(str(invoice[name])) == Decimal(quote[name]), name
    after = await _standing(db, tenant_id)
    assert after[:3] == before[:3]
    assert after[3] == before[3] + 1

    assert [row["id"] for row in (await client.get(Q, params={"status": "invoiced"})).json()] == [quote["id"]]
    assert (await client.get(Q, params={"status": "open"})).json() == []


@pytest.mark.asyncio
async def test_an_expired_quotation_asks_before_its_prices_are_used(shop):  # noqa: F811
    client, db, _ = shop
    product = await _product(client)
    assert (await client.patch(f"{T}/settings", json={"quotation_days": 3})).status_code == 200
    quote = await _quote(client, _body(product))
    await db.execute("UPDATE tenant_data.quotations SET valid_until = valid_until - 4 WHERE id = $1", UUID(quote["id"]))

    assert (await client.get(f"{Q}/{quote['id']}")).json()["expired"] is True
    assert len((await client.get(Q, params={"status": "expired"})).json()) == 1
    assert (await client.post(f"{Q}/{quote['id']}/invoice", json={})).status_code == 409
    made = await client.post(f"{Q}/{quote['id']}/invoice", json={"accept_expired": True})
    assert made.status_code == 200, made.text
    assert made.json()["invoice_id"]


@pytest.mark.asyncio
async def test_a_pack_line_and_both_papers(shop):  # noqa: F811
    client, _, _ = shop
    product = await _product(client)
    pack = await client.post(
        f"{T}/products/{product}/packs", json={"name_en": "box", "name_bn": "বাক্স", "factor": "12", "sell_price": "1000"}
    )
    assert pack.status_code == 201, pack.text
    quote = await _quote(client, _body(product, discount="0", lines=[
        {"product_id": product, "description": "A", "pack_id": pack.json()["id"], "pack_qty": "2", "pack_price": "1000", "vat_rate_pct": "0"},
    ]))
    assert Decimal(quote["total_amount"]) == 2000
    assert quote["lines"][0]["pack_name_en"] == "box"
    assert Decimal(quote["lines"][0]["qty"]) == 24
    for lang in ("en", "bn"):
        paper = await client.get(f"{Q}/{quote['id']}/pdf", params={"lang": lang})
        assert paper.status_code == 200 and paper.content.startswith(b"%PDF"), lang
    sale = (await client.post(f"{Q}/{quote['id']}/invoice", json={})).json()
    invoice = (await client.get(f"{T}/invoices/{sale['invoice_id']}")).json()
    assert Decimal(str(invoice["total_amount"])) == 2000


@pytest.mark.asyncio
async def test_bad_lines_are_refused_and_another_shop_sees_nothing(shop):  # noqa: F811
    client, _, _ = shop
    product = await _product(client)
    half = _body(product)
    half["lines"][0]["qty"] = "1.5"
    assert (await client.post(Q, json=half)).status_code == 422
    assert (await client.post(Q, json=_body(str(uuid4())))).status_code == 400
    assert (await client.post(Q, json=_body(product, customer_id=str(uuid4())))).status_code == 404
    quote = await _quote(client, _body(product))

    other = await seed_demo(_migrate_dsn())
    try:
        base = f"http://{other['subdomain']}.localhost"
        login = await client.post(f"{base}{T}/auth/login", headers={"Authorization": ""},
                                  json={"username": other["username"], "password": other["password"]})
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
        assert (await client.get(f"{base}{Q}", headers=headers)).json() == []
        assert (await client.get(f"{base}{Q}/{quote['id']}", headers=headers)).status_code == 404
        refused = await client.post(f"{base}{Q}/{quote['id']}/invoice", json={}, headers=headers)
        assert refused.status_code == 404
    finally:
        await drop_tenant(_migrate_dsn(), other["tenant_id"])


@pytest.mark.asyncio
async def test_a_cancelled_invoice_frees_the_quotation(shop):  # noqa: F811
    client, _db, _tenant = shop
    quote = await _quote(client, _body(await _product(client)))
    url = f"{Q}/{quote['id']}/invoice"
    first = (await client.post(url, json={})).json()
    cancelled = await client.post(f"{T}/invoices/{first['invoice_id']}/cancel", json={})
    assert cancelled.status_code == 200, cancelled.text

    assert [row["id"] for row in (await client.get(Q, params={"status": "open"})).json()] == [quote["id"]]
    assert (await client.get(Q, params={"status": "invoiced"})).json() == []
    second = await client.post(url, json={})
    assert second.status_code == 200, second.text
    assert second.json()["invoice_id"] != first["invoice_id"]
    assert (await client.post(url, json={})).json()["invoice_id"] == second.json()["invoice_id"]


@pytest.mark.asyncio
async def test_a_request_id_is_for_one_quotation(shop):  # noqa: F811
    client, _db, _tenant = shop
    body = _body(await _product(client))
    await _quote(client, body)
    other = await client.post(Q, json={**body, "discount": "20"})
    assert other.status_code == 409 and "already used" in other.text, other.text


@pytest.mark.asyncio
async def test_rounding_set_later_does_not_change_the_offer(shop):  # noqa: F811
    client, _db, _tenant = shop
    quote = await _quote(client, _body(await _product(client)))
    saved = await client.patch(f"{T}/settings", json={"sale_line_decimals": 0, "bill_total_decimals": 0})
    assert saved.status_code == 200, saved.text
    made = await client.post(f"{Q}/{quote['id']}/invoice", json={})
    assert made.status_code == 200, made.text
    invoice = (await client.get(f"{T}/invoices/{made.json()['invoice_id']}")).json()
    assert Decimal(quote["total_amount"]) % 1 != 0
    assert Decimal(str(invoice["total_amount"])) == Decimal(quote["total_amount"])
