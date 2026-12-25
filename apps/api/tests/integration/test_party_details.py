"""Type, delivery address, payment details and custom fields of customers and suppliers, on the scratch database."""

from __future__ import annotations

import os
from uuid import uuid4

import pytest

from tests.integration.test_pos_e2e import live_settings  # noqa: F401
from tests.integration.test_sale_integrity import shop  # noqa: F401
from tests.integration.test_staff_access import _staff

pytestmark = pytest.mark.skipif(
    not (
        os.getenv("INTEGRATION_TEST") == "1"
        and os.getenv("MIGRATE_DATABASE_URL")
        and os.getenv("DATABASE_URL")
    ),
    reason="Set INTEGRATION_TEST=1, MIGRATE_DATABASE_URL and DATABASE_URL to run the party detail checks",
)

T = "/v1/tenant"
PAID_TO = {
    "trade_license_no": "TRAD/123", "bank_name": "Sonali Bank", "bank_branch": "Munshiganj",
    "bank_account_name": "Rahim Traders", "bank_account_no": "0012345678901", "bank_routing_no": "200591234",
    "wallet_type": "bkash", "wallet_no": "01711000000",
}


async def test_customer_type_address_and_custom_fields(shop):  # noqa: F811
    client, db, tenant_id = shop
    await db.execute(
        "INSERT INTO tenant_data.customers (tenant_id, code, name_en, name_bn) VALUES ($1, 'OLD', 'Old', 'Old')",
        tenant_id)
    made = await client.post(f"{T}/customers", json={
        "code": "W1", "name_en": "Depot", "customer_type": "wholesale", "delivery_address": "  Ghat road ",
        "attributes": {" Route ": " North ", "Empty": " "}})
    assert made.status_code == 201, made.text
    made = made.json()
    assert (made["customer_type"], made["delivery_address"], made["attributes"]) == (
        "wholesale", "Ghat road", {"Route": "North"})
    path = f"{T}/customers/{made['id']}"

    # An old client sends none of the new fields: nothing changes.
    kept = (await client.patch(path, json={"phone": "01711"})).json()
    assert (kept["customer_type"], kept["delivery_address"], kept["attributes"]) == (
        "wholesale", "Ghat road", {"Route": "North"})

    async def codes(query=""):
        return [(c["code"], c["customer_type"]) for c in (await client.get(f"{T}/customers{query}")).json()]

    assert await codes() == [("OLD", "retail"), ("W1", "wholesale")]
    assert await codes("?customer_type=wholesale") == [("W1", "wholesale")]
    assert await codes("?customer_type=retail") == [("OLD", "retail")]
    assert (await client.get(f"{T}/customers?customer_type=vip")).status_code == 422

    cleared = (await client.patch(path, json={
        "customer_type": "retail", "delivery_address": "", "attributes": None})).json()
    assert (cleared["customer_type"], cleared["delivery_address"], cleared["attributes"]) == ("retail", None, {})


async def test_supplier_payment_details_are_saved_kept_and_cleared(shop):  # noqa: F811
    client, _db, _tenant = shop
    made = await client.post(f"{T}/suppliers", json={
        "code": "S1", "name_en": "Rahim", **PAID_TO, "bank_name": " Sonali Bank ", "attributes": {"Van": "2"}})
    assert made.status_code == 201, made.text
    path = f"{T}/suppliers/{made.json()['id']}"

    await client.patch(path, json={"phone": "01711"})
    row = (await client.get(f"{T}/suppliers")).json()["items"][0]
    assert {k: row[k] for k in PAID_TO} == PAID_TO and row["attributes"] == {"Van": "2"}

    cleared = (await client.patch(path, json={
        "bank_name": "", "wallet_type": None, "wallet_no": None, "attributes": {}})).json()
    assert {k: cleared[k] for k in PAID_TO} == {
        **PAID_TO, "bank_name": None, "wallet_type": None, "wallet_no": None}
    assert cleared["attributes"] == {}
    assert (await client.patch(path, json={"wallet_type": "paypal"})).status_code == 422

    due = await client.post(f"{path}/opening-due", json={"amount": "100", "request_id": str(uuid4())})
    assert due.status_code == 200 and due.json()["trade_license_no"] == "TRAD/123", due.text


@pytest.mark.parametrize("who, code", [("customers", "C1"), ("suppliers", "S1")])
async def test_at_most_twenty_custom_fields(shop, who, code):  # noqa: F811
    client, _db, _tenant = shop
    fields = {f"f{n}": "x" for n in range(21)}
    body = {"code": code, "name_en": "A"}
    assert (await client.post(f"{T}/{who}", json={**body, "attributes": fields})).status_code == 422
    fields.pop("f20")
    made = await client.post(f"{T}/{who}", json={**body, "attributes": fields})
    assert made.status_code == 201 and made.json()["attributes"] == fields
    path = f"{T}/{who}/{made.json()['id']}"
    assert (await client.patch(path, json={"attributes": {**fields, "f20": "x"}})).status_code == 422


async def test_a_cashier_sees_no_supplier(shop):  # noqa: F811
    client, _db, _tenant = shop
    made = (await client.post(f"{T}/suppliers", json={"code": "S1", "name_en": "Rahim", **PAID_TO})).json()
    _id, _name, cashier = await _staff(client, "cashier")
    assert (await client.get(f"{T}/suppliers", headers=cashier)).status_code == 403
    changed = await client.patch(f"{T}/suppliers/{made['id']}", json={"wallet_no": "01999"}, headers=cashier)
    assert changed.status_code == 403
