"""Delivery details of a sale against a real PostgreSQL (scratch database only)."""

from __future__ import annotations

import os
import uuid

import pytest

from core.clock import shop_now

from tests.integration.test_invoice_money import INVOICES, _customer, _invoice, _product
from tests.integration.test_pos_e2e import live_settings  # noqa: F401
from tests.integration.test_sale_integrity import shop  # noqa: F401

pytestmark = pytest.mark.skipif(os.environ.get("INTEGRATION_TEST") != "1", reason="needs a real database")


async def test_delivery_details_are_kept_on_the_sale(shop):
    client, admin, tenant_id = shop
    today = shop_now().date().isoformat()
    product = await _product(client)
    customer = await _customer(client, f"D-{uuid.uuid4().hex[:6]}")
    await admin.execute(
        "UPDATE tenant_data.customers SET delivery_address = 'Old bazar' WHERE id = $1", uuid.UUID(customer))
    await admin.execute(
        "UPDATE platform.tenant_settings SET invoice_terms = 'No return' WHERE tenant_id = $1", tenant_id)
    people = (await client.get(f"{INVOICES}/salespeople")).json()

    line = {"product_id": str(product), "description": "Item", "qty": 2, "unit_price": 10, "vat_rate_pct": 0}
    body = {"customer_id": customer, "lines": [line], "salesperson_id": people[0]["id"], "delivered_by": "Rahim"}
    made = (await client.post(INVOICES, json=body)).json()
    assert (made["delivery_address"], made["terms"], made["delivered_by"]) == ("Old bazar", "No return", "Rahim")

    # A draft has no challan; an issued invoice has one, and the sale counts for its salesperson.
    challan = f"/v1/tenant/receipts/{made['id']}/challan"
    assert (await client.get(challan)).status_code == 409
    assert (await client.post(f"{INVOICES}/{made['id']}/issue")).status_code == 200
    paper = await client.get(challan, params={"lang": "bn"})
    assert paper.status_code == 200 and paper.content.startswith(b"%PDF")
    report = (await client.get("/v1/tenant/reports/sales", params={"by": "salesperson", "date_from": today, "date_to": today})).json()
    assert people[0]["name"] in [row["name"] for row in report["rows"]]

    await admin.execute(
        "UPDATE tenant_data.customers SET delivery_address = 'New road' WHERE id = $1", uuid.UUID(customer))
    assert (await client.get(f"{INVOICES}/{made['id']}")).json()["delivery_address"] == "Old bazar"

    # Staff of another shop (or of none) are not salespeople here.
    refused = await client.post(INVOICES, json={**body, "salesperson_id": str(uuid.uuid4())})
    assert refused.status_code == 404
