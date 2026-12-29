"""Standard catalog import on the scratch database: all rows land once, only in that shop."""

from __future__ import annotations

import os

import asyncpg
import pytest
from httpx import ASGITransport, AsyncClient

from core.config import clear_settings_cache
from services.catalog_data import CATEGORIES, EXPENSE_CATEGORIES
from tests.integration.seed import drop_tenant, seed_demo

pytestmark = pytest.mark.skipif(
    not (
        os.getenv("INTEGRATION_TEST") == "1"
        and os.getenv("MIGRATE_DATABASE_URL")
        and os.getenv("DATABASE_URL")
    ),
    reason="Set INTEGRATION_TEST=1, MIGRATE_DATABASE_URL and DATABASE_URL",
)


@pytest.fixture
def live_settings(monkeypatch):
    # conftest sets TESTING=1, which makes the app skip the database.
    monkeypatch.setenv("TESTING", "0")
    monkeypatch.setenv("ALLOW_TENANT_OVERRIDE", "true")
    clear_settings_cache()
    yield
    clear_settings_cache()


async def test_catalog_import(live_settings):
    from core.config import get_settings
    from main import app

    settings = get_settings()
    dsn = settings.normalize_dsn(settings.migrate_database_url)
    seeded = await seed_demo(dsn)
    total = sum(len(c["items"]) for c in CATEGORIES)
    try:
        async with app.router.lifespan_context(app):
            transport = ASGITransport(app=app)
            async with AsyncClient(
                transport=transport, base_url=f"http://{seeded['subdomain']}.localhost"
            ) as client:
                login = await client.post(
                    "/v1/tenant/auth/login",
                    json={"username": seeded["username"], "password": seeded["password"]},
                )
                auth = {"Authorization": f"Bearer {login.json()['access_token']}"}

                async def load(**body):
                    res = await client.post("/v1/tenant/catalog/import", json=body, headers=auth)
                    assert res.status_code == 200, res.text
                    return res.json()

                async def all_products():
                    found = []
                    while True:
                        res = await client.get(f"/v1/tenant/products?limit=500&offset={len(found)}", headers=auth)
                        found += res.json()
                        if len(found) >= int(res.headers["X-Total-Count"]):
                            return found

                one = await load(skus=["STD-RIC-001"], prices={"STD-RIC-001": "72.50"}, vat_rate_pct="5")
                assert (one["created"], one["skipped"], one["categories_created"]) == (1, 0, 1)

                # Only the priced item reaches the till.
                await load(categories=["pulses"])
                sync = (await client.get("/v1/tenant/pos/sync", headers=auth)).json()
                assert [p["sku"] for p in sync["products"]] == ["STD-RIC-001"]

                # The till gets the brand and its maker.
                await load(skus=["STD-SPC-B001"], prices={"STD-SPC-B001": "110"})
                sync = (await client.get("/v1/tenant/pos/sync", headers=auth)).json()
                turmeric = next(p for p in sync["products"] if p["sku"] == "STD-SPC-B001")
                assert (turmeric["brand"], turmeric["manufacturer"]) == ("Radhuni", "Square Food & Beverage")

                rest = await load(all=True, expense_categories=True)
                assert rest["created"] == total - 2 - 10
                assert rest["skipped"] == 12
                assert rest["expense_categories_created"] == len(EXPENSE_CATEGORIES)

                again = await load(all=True, expense_categories=True)
                assert (again["created"], again["expense_categories_created"]) == (0, 0)

                products = await all_products()
                assert len(products) == total
                rice = next(p for p in products if p["sku"] == "STD-RIC-001")
                assert float(rice["sell_price"]) == 72.5 and float(rice["vat_rate_pct"]) == 5
                oil = next(p for p in products if p["name_en"] == "Radhuni Mustard Oil 500 ml")
                assert (oil["brand"], oil["manufacturer"]) == ("Radhuni", "Square Food & Beverage")
                assert oil["sell_price"] is None and rice["brand"] is None
                assert rice["category_id"] and rice["barcode"] and not rice["marketplace_enabled"]

                saved = await client.patch(
                    "/v1/tenant/settings",
                    json={"bank_name": "Sonali Bank", "bank_branch": "Motijheel", "address_en": "12 Road"},
                    headers=auth,
                )
                assert saved.status_code == 200, saved.text
                assert saved.json()["bank_branch"] == "Motijheel"

                invoice = await client.post(
                    "/v1/tenant/invoices",
                    json={
                        "invoice_no": "CAT-1",
                        "lines": [{"description": "Rice", "qty": 1, "unit_price": "72.50", "vat_rate_pct": "0"}],
                    },
                    headers=auth,
                )
                assert invoice.status_code == 201, invoice.text
                invoice_id = invoice.json()["id"]
                slip = await client.get(f"/v1/tenant/receipts/{invoice_id}", headers=auth)
                assert "12 Road" in slip.text and "Branch: Motijheel" in slip.text
                for url in (f"/v1/tenant/receipts/{invoice_id}/pdf", f"/v1/tenant/invoices/{invoice_id}/mushak"):
                    assert (await client.get(url, headers=auth)).content.startswith(b"%PDF"), url

                tags = await client.post(
                    "/v1/tenant/products/labels",
                    json={"items": [{"product_id": rice["id"], "copies": 3}], "layout": "a4"},
                    headers=auth,
                )
                assert tags.status_code == 200 and tags.content.startswith(b"%PDF"), tags.text
                assert (await client.get(f"/v1/tenant/products/{rice['id']}/label", headers=auth)).status_code == 200

                style = await client.post(
                    "/v1/tenant/products",
                    json={"sku": "SHIRT", "name_en": "Shirt", "name_bn": "শার্ট", "sell_price": "500", "brand": "Aarong"},
                    headers=auth,
                )
                assert style.status_code == 201, style.text
                url = f"/v1/tenant/products/{style.json()['id']}/variants"
                grid = {"sizes": ["M", "L"], "colors": ["লাল", "নীল"]}
                made = await client.post(url, json=grid, headers=auth)
                assert made.json() == {"created": 4, "skipped": 0}, made.text
                assert (await client.post(url, json=grid, headers=auth)).json() == {"created": 0, "skipped": 4}

                products = await all_products()
                group = [p for p in products if p["variant_group"] == style.json()["id"]]
                variants = [p for p in group if p["size"]]
                assert len(group) == 5 and len({p["barcode"] for p in variants}) == 4
                assert {p["brand"] for p in group} == {"Aarong"}

                # A known brand fills in its maker; the shop's own maker is kept, also on variants.
                async def add(**extra):
                    res = await client.post(
                        "/v1/tenant/products", json={"name_en": "Soap", "name_bn": "সাবান", **extra}, headers=auth
                    )
                    assert res.status_code == 201, res.text
                    return res.json()

                assert (await add(sku="LUX", brand="lux"))["manufacturer"] == "Unilever Bangladesh"
                own = await add(sku="OWN", brand="Own label", manufacturer="Local maker")
                await client.post(f"/v1/tenant/products/{own['id']}/variants", json={"sizes": ["S"]}, headers=auth)
                listed = (await client.get("/v1/tenant/products", headers=auth)).json()
                assert next(p for p in listed if p["sku"] == "OWN-S")["manufacturer"] == "Local maker"
                brands = (await client.get("/v1/tenant/products/brands", headers=auth)).json()
                assert {"name": "Own label", "manufacturer": "Local maker"} in brands
                assert [b["name"] for b in brands if b["name"].lower() == "lux"] == ["Lux"]
                assert "Shirt (M, লাল)" in {p["name_en"] for p in variants}
                assert not next(p for p in group if not p["size"])["is_active"]
                again = await client.post(f"/v1/tenant/products/{variants[0]['id']}/variants", json=grid, headers=auth)
                assert again.status_code == 409

                category = await client.post(
                    "/v1/tenant/products/categories", json={"name_en": "Own range"}, headers=auth
                )
                assert category.status_code == 201, category.text
                named = await client.get("/v1/tenant/products/categories", headers=auth)
                assert "Own range" in [c["name_en"] for c in named.json()]

                edited = await client.patch(
                    f"/v1/tenant/products/{rice['id']}",
                    json={
                        "barcode": "8901234567890", "category_id": category.json()["id"], "hs_code": "1006.30",
                        "shelf_location": "A-3", "reorder_level": "5", "attributes": {"Origin": "Dinajpur"},
                    },
                    headers=auth,
                )
                assert edited.status_code == 200, edited.text
                assert edited.json()["attributes"] == {"Origin": "Dinajpur"}
                taken = await client.patch(
                    f"/v1/tenant/products/{group[0]['id']}", json={"barcode": "8901234567890"}, headers=auth
                )
                assert taken.status_code == 409, taken.text

                # Two deliveries: the later one expires first, so it is sold first.
                async def receive(**extra):
                    res = await client.post(
                        "/v1/tenant/inventory/receive",
                        json={"sku": "STD-RIC-001", "qty": 5, "unit_cost": "60", **extra},
                        headers=auth,
                    )
                    assert res.status_code == 201, res.text

                async def batches():
                    res = await client.get("/v1/tenant/inventory/batches?sku=STD-RIC-001", headers=auth)
                    return [(b["batch_no"], float(b["quantity_remaining"])) for b in res.json()], res.json()

                await receive()
                await receive(batch_no="B2", expiry_date="2020-01-31")
                sold = await client.post(
                    "/v1/tenant/inventory/adjust", json={"sku": "STD-RIC-001", "qty": 2}, headers=auth
                )
                assert sold.status_code == 201, sold.text
                left, rows = await batches()
                assert left == [("B2", 3.0), (None, 5.0)]
                expiring = (await client.get("/v1/tenant/inventory/expiring", headers=auth)).json()
                assert [b["batch_no"] for b in expiring] == ["B2"]
                fixed = await client.patch(
                    f"/v1/tenant/inventory/batches/{rows[1]['id']}",
                    json={"batch_no": "B1", "expiry_date": "2019-01-31"},
                    headers=auth,
                )
                assert fixed.status_code == 204, fixed.text
                assert (await batches())[0] == [("B1", 5.0), ("B2", 3.0)]

                # The HS code reaches the VAT register.
                billed = await client.post(
                    "/v1/tenant/invoices",
                    json={"invoice_no": "CAT-2", "lines": [{
                        "product_id": rice["id"], "description": "Rice", "qty": 1,
                        "unit_price": "72.50", "vat_rate_pct": "0"}]},
                    headers=auth,
                )
                issued = await client.post(f"/v1/tenant/invoices/{billed.json()['id']}/issue", headers=auth)
                assert issued.status_code == 200, issued.text
                conn = await asyncpg.connect(dsn)
                try:
                    assert await conn.fetchval(
                        "SELECT hs_code FROM tenant_data.vat_sales_register_lines "
                        "WHERE tenant_id = $1 AND invoice_no = 'CAT-2'",
                        seeded["tenant_id"],
                    ) == "1006.30"
                finally:
                    await conn.close()

                listed = (await client.get("/v1/tenant/catalog", headers=auth)).json()
                assert all(i["imported"] for c in listed["categories"] for i in c["items"])
    finally:
        await drop_tenant(dsn, seeded["tenant_id"])
