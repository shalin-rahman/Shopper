"""Long lists in pages, one query for purchase order lines, and the till's changes-only sync (V23)."""

from __future__ import annotations


import asyncpg
import pytest

from tests.integration.test_reports_and_admin import (  # noqa: F401
    _client,
    _login,
    _sale,
    _seeded_app,
    live_settings,
    pytestmark,
)

API = "/v1/tenant"


async def _made(client, path: str, body: dict) -> dict:
    got = await client.post(f"{API}{path}", json=body)
    assert got.status_code in (200, 201), got.text
    return got.json()


async def _product(client, sku: str, **extra) -> dict:
    body = {"sku": sku, "name_en": f"Item {sku}", "name_bn": f"পণ্য {sku}", "buy_price": "60",
            "sell_price": "100", "stock_quantity": 10, **extra}
    return await _made(client, "/products", body)


async def _get(client, path: str, **params):
    got = await client.get(f"{API}{path}", params=params)
    assert got.status_code == 200, got.text
    return got.json(), int(got.headers["x-total-count"])


async def _pages_add_up(client, path: str, rows=lambda body: body, **params) -> list[str]:
    """Pages of two, and their ids together: the whole list, in order, each with the same total."""
    whole, total = await _get(client, path, **params)
    ids = [row["id"] for row in rows(whole)]
    assert len(ids) == total >= 3
    paged = []
    for offset in range(0, total, 2):
        page, of = await _get(client, path, limit=2, offset=offset, **params)
        assert of == total
        paged += [row["id"] for row in rows(page)]
    assert paged == ids
    for bad in ({"limit": 0}, {"limit": 501}, {"offset": -1}):
        assert (await client.get(f"{API}{path}", params=bad)).status_code == 422
    return ids


async def _found(client, path: str, q: str, rows=lambda body: body, **params) -> list[str]:
    body, total = await _get(client, path, q=q, **params)
    assert total == len(rows(body))
    return [row["id"] for row in rows(body)]


@pytest.mark.asyncio
async def test_lists_come_in_pages_and_can_be_searched(live_settings):  # noqa: F811
    async with _seeded_app() as (app, shops, dsn), _client(app, shops[0]["subdomain"]) as client:
        client.headers.update(await _login(client, shops[0]["username"], shops[0]["password"]))
        tenant = shops[0]["tenant_id"]

        for n in range(3):
            await _product(client, f"LL-{n}", brand="Zeta" if n == 1 else None)
        await _pages_add_up(client, "/products")
        (one,) = await _found(client, "/products", " zeta ")
        assert await _found(client, "/products", "পণ্য LL-1") == [one]
        assert await _found(client, "/products", "%") == await _found(client, "/products", "_") == []

        people = [
            await _made(client, "/customers", {"code": f"L{n}", "name_en": f"Buyer {n}", "phone": f"0171100000{n}",
                                               "customer_type": "wholesale" if n else "retail"})
            for n in range(4)
        ]
        await _pages_add_up(client, "/customers")
        await _pages_add_up(client, "/customers", customer_type="wholesale")
        assert await _found(client, "/customers", "1711000002") == [people[2]["id"]]
        assert await _found(client, "/customers", "buyer 0", customer_type="wholesale") == []

        suppliers = [await _made(client, "/suppliers", {"code": f"S{n}", "name_en": f"Maker {n}"}) for n in range(3)]
        items = lambda body: body["items"]  # noqa: E731
        await _pages_add_up(client, "/suppliers", items)
        assert await _found(client, "/suppliers", "maker 2", items) == [suppliers[2]["id"]]

        orders = []
        db = await asyncpg.connect(dsn)
        try:
            for n in range(3):
                supplier = suppliers[n]["id"]
                po = (await db.fetchval(
                    "INSERT INTO tenant_data.purchase_orders (tenant_id, supplier_id, po_no, status, total_amount,"
                    " balance_due, is_opening) VALUES ($1, $2, $3, 'received', 100, 100, $4) RETURNING id",
                    tenant, supplier, f"LPO-{n}", n == 2))
                orders.append(str(po))
                await db.execute(
                    "INSERT INTO tenant_data.supplier_payments (tenant_id, supplier_id, payment_no, amount,"
                    " payment_method, ref_no) VALUES ($1, $2, $3, 10, 'cash', $4)",
                    tenant, supplier, f"LPAY-{n}", f"REF-{n}")
                await db.execute(
                    "INSERT INTO tenant_data.debit_notes (tenant_id, reference_id, po_id, supplier_id, note_no,"
                    " reason, adjustment_amount_taxable, adjustment_amount_vat, total_adjustment)"
                    " VALUES ($1, $2, $2, $3, $4, $5, 1, 0, 1)",
                    tenant, po, supplier, f"LDN-{n}", "Torn" if n == 1 else "Damaged")
                await db.execute(
                    "INSERT INTO tenant_data.customer_collections (tenant_id, customer_id, amount, payment_method,"
                    " collection_date, reference_no) VALUES ($1, $2, 5, 'cash', CURRENT_DATE, $3)",
                    tenant, people[n % 2]["id"], f"RCPT-{n}")
        finally:
            await db.close()

        await _pages_add_up(client, "/procurement/po", with_opening=True)
        assert (await _get(client, "/procurement/po"))[1] == 2
        assert await _found(client, "/procurement/po", "lpo-1") == [orders[1]]
        assert await _found(client, "/procurement/po", "maker 0") == [orders[0]]
        await _pages_add_up(client, "/procurement/payments")
        assert len(await _found(client, "/procurement/payments", "ref-2")) == 1
        assert len(await _found(client, "/procurement/payments", "maker 2")) == 1
        await _pages_add_up(client, "/procurement/returns")
        assert len(await _found(client, "/procurement/returns", "torn")) == 1
        assert len(await _found(client, "/procurement/returns", "lpo-1")) == 1
        # A page of rows names its own suppliers, customers and orders: no whole list to look them up in.
        returns, _ = await _get(client, "/procurement/returns")
        assert {row["po_no"] for row in returns} == {"LPO-0", "LPO-1", "LPO-2"}
        payments, _ = await _get(client, "/procurement/payments")
        assert {row["supplier_en"] for row in payments} == {"Maker 0", "Maker 1", "Maker 2"}
        ordered, _ = await _get(client, "/procurement/po")
        assert {row["supplier_en"] for row in ordered} == {"Maker 0", "Maker 1"}
        collected, _ = await _get(client, "/customers/collections", customer_id=people[1]["id"])
        assert (collected[0]["customer_code"], collected[0]["customer_en"]) == ("L1", "Buyer 1")
        await _pages_add_up(client, "/customers/collections")
        assert len(await _found(client, "/customers/collections", "rcpt-2")) == 1
        assert len(await _found(client, "/customers/collections", "buyer 0")) == 2
        assert (await _get(client, "/customers/collections", customer_id=people[1]["id"]))[1] == 1


@pytest.mark.asyncio
async def test_the_lines_of_fifty_orders_are_read_in_one_query(live_settings, monkeypatch):  # noqa: F811
    async with _seeded_app() as (app, shops, _), _client(app, shops[0]["subdomain"]) as client:
        client.headers.update(await _login(client, shops[0]["username"], shops[0]["password"]))
        product = await _product(client, "PL-1")
        supplier = await _made(client, "/suppliers", {"code": "PL", "name_en": "Lines Ltd"})
        for n in range(50):
            await _made(client, "/procurement/po", {
                "supplier_id": supplier["id"], "po_no": f"PL-{n}",
                "lines": [{"product_id": product["id"], "qty": n + 1, "unit_cost": "2"}]})

        read, real = [], asyncpg.Connection.fetch

        async def counted(self, query, *args, **kwargs):
            if "po_lines" in query:
                read.append(query)
            return await real(self, query, *args, **kwargs)

        monkeypatch.setattr(asyncpg.Connection, "fetch", counted)
        orders, total = await _get(client, "/procurement/po")
        assert (total, len(read)) == (50, 1)
        assert {o["po_no"]: float(o["lines"][0]["qty"]) for o in orders} == {f"PL-{n}": n + 1 for n in range(50)}


@pytest.mark.asyncio
async def test_sync_since_returns_only_what_changed(live_settings):  # noqa: F811
    async with _seeded_app() as (app, shops, _), _client(app, shops[0]["subdomain"]) as client:
        client.headers.update(await _login(client, shops[0]["username"], shops[0]["password"]))
        kept = await _made(client, "/products/categories", {"name_en": "Kept"})
        dropped = await _made(client, "/products/categories", {"name_en": "Dropped"})
        priced, gone, packed, sold = [await _product(client, f"SY-{n}") for n in range(4)]
        payer = await _made(client, "/customers", {"code": "SY1", "name_en": "Owes", "phone": "01711999999"})

        async def sync(**params) -> dict:
            got = await client.get(f"{API}/pos/sync", params=params)
            assert got.status_code == 200, got.text
            return got.json()

        def ids(rows) -> set[str]:
            return {row["id"] for row in rows}

        full = await sync()
        assert "removed" not in full
        assert {priced["id"], gone["id"], packed["id"], sold["id"]} <= ids(full["products"])

        nothing = await sync(since=full["server_time"])
        assert (nothing["products"], nothing["categories"], nothing["customers"]) == ([], [], [])
        assert nothing["removed"] == {"products": [], "categories": []}
        assert nothing["shop"] == full["shop"]

        patched = await client.patch(f"{API}/products/{priced['id']}", json={"sell_price": "120"})
        assert patched.status_code == 200, patched.text
        await _made(client, f"/products/{packed['id']}/packs", {"name_en": "Box", "factor": "12"})
        assert (await client.delete(f"{API}/products/{gone['id']}")).status_code == 204
        assert (await client.delete(f"{API}/products/categories/{dropped['id']}")).status_code == 204
        renamed = await client.patch(f"{API}/products/categories/{kept['id']}", json={"name_en": "Renamed"})
        assert renamed.status_code == 200, renamed.text

        changed = await sync(since=nothing["server_time"])
        assert ids(changed["products"]) == {priced["id"], packed["id"]}
        assert changed["removed"] == {"products": [gone["id"]], "categories": [dropped["id"]]}
        assert ids(changed["categories"]) == {kept["id"]}
        assert changed["customers"] == []

        # A sale moves stock and what the customer owes.
        await _sale(client, sold["id"], customer_id=payer["id"])
        after = await sync(since=changed["server_time"])
        assert ids(after["products"]) == {sold["id"]}
        assert ids(after["customers"]) == {payer["id"]}
        assert float(after["customers"][0]["due"]) > 0

        assert (await client.get(f"{API}/pos/sync", params={"since": "yesterday"})).status_code == 422


@pytest.mark.asyncio
async def test_a_picker_finds_a_product_or_customer_without_the_whole_list(live_settings):  # noqa: F811
    async with _seeded_app() as (app, shops, _), _client(app, shops[0]["subdomain"]) as client:
        client.headers.update(await _login(client, shops[0]["username"], shops[0]["password"]))

        soap = await _product(client, "PK-1", manufacturer="Keya", color="Maroon", unit="pcs")
        other = await _product(client, "PK-10")
        unpriced = await _product(client, "PK-2", sell_price=None)
        pack = await _made(client, f"/products/{soap['id']}/packs",
                           {"name_en": "Box", "factor": "12", "barcode": "BOX-777"})

        assert await _found(client, "/products", "keya") == [soap["id"]]
        assert await _found(client, "/products", "maroon") == [soap["id"]]
        assert await _found(client, "/products", "box-77") == [soap["id"]]
        # A scanner's code is taken whole: PK-1 is not PK-10.
        for code in ("PK-1", soap["barcode"], soap["qr_payload"], "BOX-777"):
            body, total = await _get(client, "/products", code=code)
            assert ([row["id"] for row in body], total) == ([soap["id"]], 1), code
        body, _total = await _get(client, "/products", ids=[soap["id"], other["id"]], with_packs=True)
        assert {row["id"]: [k["id"] for k in row["packs"]] for row in body} == {
            soap["id"]: [pack["id"]], other["id"]: []}
        body, total = await _get(client, "/products", sellable=True, q="PK-")
        assert unpriced["id"] not in {row["id"] for row in body} and total == 2
        body, _total = await _get(client, "/products", q="PK-1")
        assert body[0]["packs"] is None

        buyer = await _made(client, "/customers", {"code": "PK-C", "name_en": "Karim", "name_bn": "করিম"})
        got = await client.get(f"{API}/customers/{buyer['id']}")
        assert got.status_code == 200 and got.json()["name_en"] == "Karim"
        assert (await client.get(f"{API}/customers/{soap['id']}")).status_code == 404
        maker = await _made(client, "/suppliers", {"code": "PK-S", "name_en": "Keya", "name_bn": "কেয়া"})
        got = await client.get(f"{API}/suppliers/{maker['id']}")
        assert got.status_code == 200 and got.json()["name_en"] == "Keya"
        assert (await client.get(f"{API}/suppliers/{soap['id']}")).status_code == 404
        await _sale(client, soap["id"], customer_id=buyer["id"])
        (invoice,) = (await client.get(f"{API}/invoices", params={"customer_id": buyer["id"]})).json()
        assert invoice["customer_name"] == "Karim"


@pytest.mark.asyncio
async def test_browsers_may_read_the_total(live_settings):  # noqa: F811
    from main import app

    cors = next(m for m in app.user_middleware if m.cls.__name__ == "CORSMiddleware")
    assert "X-Total-Count" in cors.kwargs.get("expose_headers", [])
