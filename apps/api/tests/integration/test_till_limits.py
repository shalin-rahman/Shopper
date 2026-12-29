"""What the till may do on its own: customers it knows, and the sales a manager should look at."""

from __future__ import annotations

import json
import os
from decimal import Decimal
from uuid import uuid4

import pytest

from core.clock import shop_today
from core.tax_numbers import HIGH_VALUE
from tests.integration.test_invoice_money import INVOICES, _collect, _customer
from tests.integration.test_party_credit import T, _open, _terms
from tests.integration.test_pos_e2e import live_settings  # noqa: F401
from tests.integration.test_sale_integrity import _order, _product, _sell, shop  # noqa: F401
from tests.integration.test_staff_access import _staff

pytestmark = pytest.mark.skipif(
    not (
        os.getenv("INTEGRATION_TEST") == "1"
        and os.getenv("MIGRATE_DATABASE_URL")
        and os.getenv("DATABASE_URL")
    ),
    reason="Set INTEGRATION_TEST=1, MIGRATE_DATABASE_URL and DATABASE_URL to run the till checks",
)

D = Decimal


def _discounted(product, discount, unit_price="89.90", qty=1):
    """One line at 7.5% VAT with a discount on the bill."""
    subtotal = D(unit_price) * qty
    vat = (subtotal * D("0.075")).quantize(D("0.01"))
    order = _order(product, qty=qty)
    order |= {"subtotal": str(subtotal), "taxAmount": str(vat), "discount": discount,
              "total": str(subtotal + vat - D(discount))}
    order["items"][0] |= {"unitPrice": unit_price, "vatAmount": str(vat)}
    return order


def _flags(sale) -> list:
    return json.loads(sale["review_flags"]) if sale["review_flags"] else []


async def _review_count(client):
    today = shop_today().isoformat()
    got = await client.get(f"{T}/reports/summary", params={"date_from": today, "date_to": today})
    return got.json()["review_count"]


async def test_the_till_gets_the_customers_and_the_discount_limit(shop):  # noqa: F811
    client, _db, _tenant = shop
    customer = await _customer(client, "C1")
    await client.patch(f"{T}/customers/{customer}", json={"phone": "01711000000"})
    await _open(client, "customers", customer, "250")

    got = (await client.get(f"{T}/pos/sync")).json()
    assert D(str(got["cashier_discount_limit_pct"])) == 5
    [row] = got["customers"]
    assert (row["id"], row["code"], row["name_en"], row["name_bn"], row["phone"], D(str(row["due"]))) == (
        customer, "C1", "C1", "C1", "01711000000", 250)

    changed = await client.patch(f"{T}/settings", json={"cashier_discount_limit_pct": "12.5"})
    assert changed.status_code == 200, changed.text
    assert D(str((await client.get(f"{T}/pos/sync")).json()["cashier_discount_limit_pct"])) == D("12.5")
    assert (await client.patch(f"{T}/settings", json={"cashier_discount_limit_pct": "101"})).status_code == 422


async def test_the_till_gets_when_its_product_list_counts_as_old(shop):  # noqa: F811
    client, _db, _tenant = shop

    async def hours():
        got = (await client.get(f"{T}/pos/sync")).json()
        return got["catalog_note_hours"], got["catalog_warn_hours"]

    assert await hours() == (1, 24)
    changed = await client.patch(f"{T}/settings", json={"catalog_note_hours": 2, "catalog_warn_hours": 48})
    assert changed.status_code == 200, changed.text
    assert await hours() == (2, 48)
    # The first is less than the second, also when only one of them is sent.
    for bad in ({"catalog_note_hours": 48}, {"catalog_warn_hours": 2}, {"catalog_note_hours": 0},
                {"catalog_warn_hours": 721}, {"catalog_note_hours": 5, "catalog_warn_hours": 5},
                {"catalog_note_hours": None}):
        refused = await client.patch(f"{T}/settings", json=bad)
        assert refused.status_code == 422, bad
    assert await hours() == (2, 48)


async def test_the_shop_sets_how_long_sales_stay_on_the_phone(shop):  # noqa: F811
    client, _db, _tenant = shop

    async def days():
        got = (await client.get(f"{T}/pos/sync")).json()["phone_sale_days"]
        assert (await client.get(f"{T}/settings")).json()["phone_sale_days"] == got
        return got

    assert await days() == 30
    _id, _name, manager = await _staff(client, "manager")
    for choice in (0, 90, 365, 30):
        changed = await client.patch(f"{T}/settings", json={"phone_sale_days": choice}, headers=manager)
        assert changed.status_code == 200, changed.text
        assert await days() == choice
    for bad in (7, -1, None):
        assert (await client.patch(f"{T}/settings", json={"phone_sale_days": bad})).status_code == 422, bad
    _id, _name, cashier = await _staff(client, "cashier")
    refused = await client.patch(f"{T}/settings", json={"phone_sale_days": 90}, headers=cashier)
    assert refused.status_code == 403
    assert await days() == 30


async def test_a_low_price_or_a_large_discount_is_kept_and_flagged(shop):  # noqa: F811
    client, db, _tenant = shop
    product = await _product(client)
    cashier, _name, _headers = await _staff(client, "cashier")
    manager, _name, _headers = await _staff(client, "manager")

    async def sell(order, seller=cashier):
        return _flags(await _sell(client, db, {**order, "soldBy": seller}))

    # 5% of 89.90 is 4.495: 4.49 is inside the limit, 4.51 is above it.
    assert await sell(_discounted(product, "0")) == []
    assert await sell(_discounted(product, "4.49")) == []
    assert await sell(_discounted(product, "4.51")) == ["discount_above_limit"]
    assert await sell(_discounted(product, "20"), manager) == []
    assert await sell(_discounted(product, "0", unit_price="80")) == ["price_below_list"]
    assert await sell(_discounted(product, "0", unit_price="95")) == []
    assert await _review_count(client) == 2

    listed = (await client.get(INVOICES, params={"review": True})).json()
    assert len(listed) == 2


async def test_a_pack_below_its_price_is_flagged(shop):  # noqa: F811
    client, db, _tenant = shop
    product = await _product(client)
    made = await client.post(f"{T}/products/{product}/packs", json={"name_en": "Box", "factor": "10"})
    assert made.status_code == 201, made.text
    pack = made.json()

    async def sell(pack_price):
        order = _order(product, qty=10)
        subtotal = D(pack_price)
        vat = (subtotal * D("0.075")).quantize(D("0.01"))
        order |= {"subtotal": str(subtotal), "taxAmount": str(vat), "total": str(subtotal + vat)}
        order["items"][0] |= {"packId": pack["id"], "packQty": 1, "packPrice": pack_price,
                              "unitPrice": str(subtotal / 10), "vatAmount": str(vat)}
        return _flags(await _sell(client, db, order))

    assert await sell("899.00") == []
    assert await sell("850.00") == ["price_below_list"]


async def test_a_walk_in_sale_linked_later_is_checked_against_the_limit(shop):  # noqa: F811
    client, db, _tenant = shop
    product, customer = await _product(client), await _customer(client, "C1")
    await _terms(client, customer, credit_limit="50")

    async def walk_in_then_collect(amount):
        sale = await _sell(client, db, _order(product))
        got = await _collect(client, customer, str(sale["id"]), amount)
        assert got.status_code == 201, got.text
        return await db.fetchval("SELECT over_credit_limit FROM tenant_data.invoices WHERE id = $1", sale["id"])

    # 96.64 owed by nobody; after a collection of 60 the customer owes 36.64, inside the limit.
    assert await walk_in_then_collect("60") is False
    assert await walk_in_then_collect("1") is True


async def test_a_customer_added_at_the_till_is_saved_once(shop):  # noqa: F811
    client, db, _tenant = shop
    product = await _product(client)

    async def sell(customer_id, phone, name="Rahim"):
        order = _order(product)
        order |= {"customerId": customer_id, "newCustomer": True, "customerName": name, "customerPhone": phone,
                  "paymentMethod": "credit", "amountPaid": "0"}
        return await _sell(client, db, order)

    async def customers():
        return (await client.get(f"{T}/customers")).json()

    first, second = str(uuid4()), str(uuid4())
    sale = await sell(first, "01711000000")
    assert str(sale["customer_id"]) == first
    # The same phone, typed again on another till, is the same customer.
    assert str((await sell(second, "01711000000"))["customer_id"]) == first
    [row] = await customers()
    assert (row["id"], row["name_en"], row["phone"]) == (first, "Rahim", "01711000000")

    # Without a phone each new id is its own customer, and sending it again adds no other.
    third = str(uuid4())
    await sell(third, None, "Karim")
    await sell(third, None, "Karim")
    assert len(await customers()) == 2


async def test_the_till_and_the_web_get_the_limit_for_the_buyers_number(shop):  # noqa: F811
    client, _db, _tenant = shop
    for page in ("pos/sync", "settings"):
        assert Decimal(str((await client.get(f"{T}/{page}")).json()["buyer_number_from"])) == HIGH_VALUE
