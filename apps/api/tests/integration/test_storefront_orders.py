"""D52: an order from the public page is only a request until the shop's staff accept it."""

from __future__ import annotations

import asyncio
from decimal import Decimal
from uuid import uuid4

from services import storefront_orders
from tests.integration.test_pos_e2e import live_settings  # noqa: F401
from tests.integration.test_role_matrix import _staff, needs_db
from tests.integration.test_sale_integrity import _product, shop  # noqa: F401

T = "/v1/tenant"
PUBLIC = "/v1/storefront/orders"


async def _selling(client, db, tenant, **settings):
    on = {"orders_enabled": True, "delivery_enabled": True, "delivery_fee": "60", **settings}
    assert (await client.patch(f"{T}/settings", json=on)).status_code == 200
    product = await _product(client)
    await db.execute("UPDATE tenant_data.products SET marketplace_enabled = TRUE WHERE id = $1::uuid", product)
    return product


def _body(product, qty="2", **more):
    return {"request_id": str(uuid4()), "name": "Rahim", "phone": "01711-000000",
            "lines": [{"product_id": product, "qty": qty}], **more}


async def _place(client, body):
    return await client.post(PUBLIC, json=body, headers={"Authorization": ""})


async def _stock(db, product):
    return await db.fetchval("SELECT stock_quantity FROM tenant_data.products WHERE id = $1::uuid", product)


@needs_db
async def test_ordering_is_off_until_the_shop_turns_it_on(shop):  # noqa: F811
    client, _db, _tenant = shop
    refused = await _place(client, _body(await _product(client)))
    assert refused.status_code == 403, refused.text


@needs_db
async def test_an_order_takes_stock_only_when_accepted(shop):  # noqa: F811
    client, db, tenant = shop
    product = await _selling(client, db, tenant)
    body = _body(product, fulfilment="delivery", address="Ward 2")
    placed = await _place(client, body)
    assert placed.status_code == 201, placed.text
    # 2 x 89.90 + 7.5% and a delivery fee of 60 at the shop's standard rate.
    assert Decimal(placed.json()["total"]) >= Decimal("253.29")
    assert await _stock(db, product) == 1000
    # The same request again is the same order.
    assert (await _place(client, body)).json()["id"] == placed.json()["id"]
    assert await db.fetchval("SELECT count(*) FROM tenant_data.storefront_orders WHERE tenant_id = $1", tenant) == 1

    _id, _name, cashier = await _staff(client, "cashier")
    order = f"{T}/orders/{placed.json()['id']}"
    early = await client.post(f"{order}/progress", json={"progress": "ready"}, headers=cashier)
    assert early.status_code == 409
    accepted = await client.post(f"{order}/accept", headers=cashier)
    assert accepted.status_code == 200, accepted.text
    got = accepted.json()
    assert got["status"] == "accepted" and got["invoice_status"] == "issued"
    assert Decimal(got["balance_due"]) == Decimal(placed.json()["total"])
    assert await _stock(db, product) == 998
    # A second press makes no second sale.
    again = await client.post(f"{order}/accept", headers=cashier)
    assert again.json()["invoice_id"] == got["invoice_id"]
    assert await _stock(db, product) == 998
    assert (await client.post(f"{order}/reject", headers=cashier)).status_code == 409
    sent = await client.post(f"{order}/progress", json={"progress": "on_the_way"}, headers=cashier)
    assert sent.json()["progress"] == "on_the_way"


@needs_db
async def test_short_stock_leaves_the_order_waiting(shop):  # noqa: F811
    client, db, tenant = shop
    product = await _selling(client, db, tenant)
    first, second = [(await _place(client, _body(product, "600"))).json()["id"] for _ in range(2)]
    assert (await client.post(f"{T}/orders/{first}/accept")).status_code == 200
    short = await client.post(f"{T}/orders/{second}/accept")
    assert short.status_code == 409, short.text
    waiting = (await client.get(f"{T}/orders?status=new")).json()
    assert [o["id"] for o in waiting] == [second]
    assert waiting[0]["invoice_id"] is None
    assert await _stock(db, product) == 400


@needs_db
async def test_one_phone_cannot_pile_up_orders(shop):  # noqa: F811
    client, db, tenant = shop
    product = await _selling(client, db, tenant)
    for phone in ("01711000000", "+880 1711 000000", "01711-000000"):
        assert (await _place(client, _body(product, phone=phone))).status_code == 201
    capped = await _place(client, _body(product, phone="8801711000000"))
    assert capped.status_code == 429, capped.text
    # A rejected order no longer counts.
    one = (await client.get(f"{T}/orders")).json()[0]["id"]
    assert (await client.post(f"{T}/orders/{one}/reject")).json()["status"] == "rejected"
    assert (await client.post(f"{T}/orders/{one}/accept")).status_code == 409
    assert (await _place(client, _body(product))).status_code == 201


@needs_db
async def test_two_phones_cannot_pass_the_shop_limit_together(shop, monkeypatch):  # noqa: F811
    client, db, tenant = shop
    product = await _selling(client, db, tenant)
    await db.execute(
        """
        INSERT INTO tenant_data.storefront_orders
            (tenant_id, request_id, customer_name, phone, fulfilment, lines, prices_include_vat, total)
        SELECT $1, gen_random_uuid(), 'Waiting', '0180000' || n, 'pickup', '[]'::jsonb, FALSE, 1
        FROM generate_series(1, 99) AS n
        """,
        tenant,
    )
    lines = storefront_orders._order_lines

    async def slow_lines(*args):
        # Holds each order between counting the waiting ones and adding itself.
        await asyncio.sleep(0.5)
        return await lines(*args)

    monkeypatch.setattr(storefront_orders, "_order_lines", slow_lines)
    both = await asyncio.gather(
        *[_place(client, _body(product, phone=phone)) for phone in ("01711000001", "01711000002")]
    )
    assert sorted(r.status_code for r in both) == [201, 429], [r.text for r in both]


@needs_db
async def test_what_cannot_be_ordered(shop):  # noqa: F811
    client, db, tenant = shop
    product = await _selling(client, db, tenant, delivery_enabled=False)
    hidden = await _product(client, "B")
    assert (await _place(client, _body(hidden))).status_code == 409
    assert (await _place(client, _body(product, fulfilment="delivery", address="x"))).status_code == 409
    assert (await _place(client, _body(product, "1.5"))).status_code == 422
    assert (await _place(client, _body(product, phone="call me"))).status_code == 422


@needs_db
async def test_a_replaced_invoice_stays_the_orders_invoice(shop):  # noqa: F811
    client, db, tenant = shop
    product = await _selling(client, db, tenant)
    order = f"{T}/orders/{(await _place(client, _body(product))).json()['id']}"
    accepted = (await client.post(f"{order}/accept")).json()
    replaced = await client.post(f"/v1/tenant/invoices/{accepted['invoice_id']}/replace", json={
        "invoice_no": "R-1", "reason": "Wrong price", "request_id": str(uuid4()),
        "lines": [{"product_id": product, "description": "A", "qty": "1", "unit_price": "90"}]})
    assert replaced.status_code == 201, replaced.text
    (now,) = (await client.get(f"{T}/orders?status=accepted")).json()
    assert now["invoice_id"] == replaced.json()["id"] and now["invoice_status"] == "issued"
