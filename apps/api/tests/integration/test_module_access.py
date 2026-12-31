"""X3: a module that is off refuses changes, keeps reads, and still takes the till's sales."""

from __future__ import annotations

import json

import pytest

from tests.integration.test_pos_e2e import live_settings  # noqa: F401
from tests.integration.test_role_matrix import needs_db
from tests.integration.test_sale_integrity import _order, _product, shop  # noqa: F401

T = "/v1/tenant"


async def _modules(db, tenant, value):
    await db.execute(
        "UPDATE platform.tenant_settings SET module_access = $2::jsonb WHERE tenant_id = $1",
        tenant, json.dumps(value))


@needs_db
@pytest.mark.parametrize("module,write,read", [
    ("inventory", "/inventory/counts", "/inventory/low-stock"),
    ("procurement", "/suppliers", "/suppliers"),
    ("procurement", "/procurement/po", "/procurement/po"),
    ("expenses", "/expenses", "/expenses"),
    ("accounting", "/accounts/banks", "/accounts/banks"),
    ("customers", "/customers", "/customers"),
])
async def test_off_module_refuses_writes_only(shop, module, write, read):  # noqa: F811
    client, db, tenant = shop
    await _modules(db, tenant, {module: False})
    refused = await client.post(T + write, json={})
    assert refused.status_code == 403, refused.text
    assert module in refused.json()["detail"]
    assert (await client.get(T + read)).status_code == 200
    # A missing key means on (D3): the empty body is now judged on its own.
    await _modules(db, tenant, {})
    assert (await client.post(T + write, json={})).status_code != 403


@needs_db
async def test_pos_off_stops_the_download_but_not_uploaded_sales(shop):  # noqa: F811
    client, db, tenant = shop
    product = await _product(client)
    await _modules(db, tenant, {"pos": False})
    assert (await client.get(f"{T}/pos/sync")).status_code == 403
    order = _order(product)
    punch = await client.post(f"{T}/pos/offline-punch", json=[order])
    assert punch.status_code == 200, punch.text
    assert punch.json()["synced_local_ids"] == [order["id"]]
    await _modules(db, tenant, {"pos": True})
    assert (await client.get(f"{T}/pos/sync")).status_code == 200
