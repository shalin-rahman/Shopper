"""The shop's Bangla QR with a bill's amount."""

from __future__ import annotations

import json
import os
from pathlib import Path
from uuid import UUID

import pytest

import routers.invoice_payments as payments
from tests.integration.test_pos_e2e import live_settings  # noqa: F401
from tests.integration.test_sale_integrity import _order, _product, _sell, shop  # noqa: F401

pytestmark = pytest.mark.skipif(
    not (
        os.getenv("INTEGRATION_TEST") == "1"
        and os.getenv("MIGRATE_DATABASE_URL")
        and os.getenv("DATABASE_URL")
    ),
    reason="Set INTEGRATION_TEST=1, MIGRATE_DATABASE_URL and DATABASE_URL to run the Bangla QR checks",
)

T = "/v1/tenant"
QR = json.loads((Path(__file__).parents[1] / "unit" / "bangla_qr.json").read_text(encoding="utf-8"))["good"][0]["text"]


@pytest.mark.asyncio
async def test_the_invoice_shows_the_shop_qr_with_what_is_due(shop, monkeypatch):  # noqa: F811
    client, db = shop[0], shop[1]
    texts = []
    real = payments._qr_png
    monkeypatch.setattr(payments, "_qr_png", lambda text: texts.append(text) or real(text))
    product = await _product(client)
    sale = await _sell(client, db, _order(product))
    url = f"{T}/invoices/{sale['id']}/bangla-qr"
    total = sale["total_amount"]
    await db.execute("UPDATE tenant_data.invoices SET amount_paid = 0, balance_due = total_amount, status = 'issued'"
                     " WHERE id = $1", UUID(str(sale["id"])))

    assert (await client.get(url)).status_code == 204  # no QR set
    saved = await client.patch(f"{T}/settings", json={"bangla_qr": QR})
    assert saved.status_code == 200 and saved.json()["bangla_qr"] == QR, saved.text
    assert (await client.get(f"{T}/pos/sync")).json()["bangla_qr"] == QR

    image = await client.get(url)
    assert (image.status_code, image.headers["content-type"]) == (200, "image/png")
    assert (await client.get(url, params={"amount": "1.50"})).status_code == 200
    assert (await client.get(url, params={"amount": "99999999"})).status_code == 200
    assert (await client.get(url, params={"amount": "0"})).status_code == 422
    full = f"54{len(f'{total:.2f}'):02d}{total:.2f}5802BD"
    assert full in texts[0] and "54041.505802BD" in texts[1] and full in texts[2]
