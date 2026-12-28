"""Excel import of products, customers and suppliers on the scratch database (D11): all or nothing."""

from __future__ import annotations

import io
import os
from uuid import uuid4

import asyncpg
import pytest
from httpx import ASGITransport, AsyncClient
from openpyxl import load_workbook

from core.config import clear_settings_cache
from scripts.check_books import check_shop
from tests.integration.seed import drop_tenant, seed_demo

pytestmark = pytest.mark.skipif(
    not (
        os.getenv("INTEGRATION_TEST") == "1"
        and os.getenv("MIGRATE_DATABASE_URL")
        and os.getenv("DATABASE_URL")
    ),
    reason="Set INTEGRATION_TEST=1, MIGRATE_DATABASE_URL and DATABASE_URL",
)

T = "/v1/tenant"
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


@pytest.fixture
def live_settings(monkeypatch):
    # conftest sets TESTING=1, which makes the app skip the database.
    monkeypatch.setenv("TESTING", "0")
    monkeypatch.setenv("ALLOW_TENANT_OVERRIDE", "true")
    clear_settings_cache()
    yield
    clear_settings_cache()


@pytest.fixture
async def shops(live_settings):
    """Two shops, each with a signed-in manager or admin, and the owner's database connection."""
    from core.config import get_settings
    from main import app

    settings = get_settings()
    dsn = settings.normalize_dsn(settings.migrate_database_url)
    seeded = [await seed_demo(dsn), await seed_demo(dsn)]
    db = await asyncpg.connect(dsn)
    clients = []
    try:
        async with app.router.lifespan_context(app):
            for shop in seeded:
                client = AsyncClient(
                    transport=ASGITransport(app=app), base_url=f"http://{shop['subdomain']}.localhost"
                )
                clients.append(client)
                login = await client.post(
                    f"{T}/auth/login", json={"username": shop["username"], "password": shop["password"]}
                )
                client.headers["Authorization"] = f"Bearer {login.json()['access_token']}"
            yield clients, db, seeded
    finally:
        for client in clients:
            await client.aclose()
        await db.close()
        for shop in seeded:
            await drop_tenant(dsn, shop["tenant_id"])


async def _template(client) -> bytes:
    res = await client.get(f"{T}/import/template")
    assert res.status_code == 200, res.text
    return res.content


async def _file(client, products=(), customers=(), suppliers=()) -> bytes:
    """The shop's template with these rows under the example row. A row is {column number: value}."""
    book = load_workbook(io.BytesIO(await _template(client)))
    for name, rows in (("Products", products), ("Customers", customers), ("Suppliers", suppliers)):
        for row in rows:
            book[name].append(row)
    out = io.BytesIO()
    book.save(out)
    return out.getvalue()


def _product(sku="A-1", name="Soap", category="Grocery", unit="pcs", buy=10, sell=12, vat=0, barcode=None,
             reorder=None, stock=None, branch=None):
    return [sku, name, None, category, unit, buy, sell, vat, barcode, reorder, stock, branch]


def _party(code="C-1", name="Karim", phone=None, address=None, bin_=None, due=None):
    return [code, name, None, phone, address, bin_, due]


async def _send(client, data: bytes, dry_run=False, expected=200, name="shop.xlsx"):
    res = await client.post(
        f"{T}/import", params={"dry_run": dry_run}, files={"file": (name, data, XLSX)}
    )
    assert res.status_code == expected, res.text
    return res.json()


async def _count(db, tenant, table) -> int:
    return await db.fetchval(f"SELECT count(*) FROM tenant_data.{table} WHERE tenant_id = $1", tenant)


def _counts(report):
    return {k: (report[k]["new"], report[k]["skipped"]) for k in ("products", "customers", "suppliers")}


NOTHING = {"products": (0, 0), "customers": (0, 0), "suppliers": (0, 0)}


async def test_the_template_itself_imports_nothing(shops):
    (client, _), _db, _ = shops
    data = await _template(client)
    for dry_run in (True, False):
        report = await _send(client, data, dry_run=dry_run)
        assert _counts(report) == NOTHING and report["errors"] == []


async def test_many_rows_land_once_and_the_books_agree(shops):
    (client, other), db, seeded = shops
    tenant = seeded[0]["tenant_id"]
    products = [
        _product(f"P-{i}", f"Item {i}", "Imported", "kg" if i % 2 else "pcs", buy=10.5, sell=12,
                 stock=2.5 if i % 2 else 3)
        for i in range(500)
    ]
    data = await _file(
        client, products,
        [_party("C-1", "Karim", due=250.75), _party("C-2", "Rahim")],
        [_party("S-1", "Depot", due=1000)],
    )
    full = {"products": (500, 0), "customers": (2, 0), "suppliers": (1, 0)}

    before = await _count(db, tenant, "products")
    dry = await _send(client, data, dry_run=True)
    assert _counts(dry) == full and dry["errors"] == [] and not dry["saved"]
    assert await _count(db, tenant, "products") == before

    done = await _send(client, data)
    assert done["saved"] and _counts(done) == full
    assert await _count(db, tenant, "products") == before + 500
    assert await check_shop(db, tenant) == []
    journals = await db.fetchval(
        "SELECT count(DISTINCT reference_id) FROM tenant_data.ledger_entries "
        "WHERE tenant_id = $1 AND reference_type = 'stock_opening'", tenant)
    assert journals == 1

    entries = await _count(db, tenant, "ledger_entries")
    again = await _send(client, data)
    assert _counts(again) == {"products": (0, 500), "customers": (0, 2), "suppliers": (0, 1)}
    assert await _count(db, tenant, "products") == before + 500
    assert await _count(db, tenant, "ledger_entries") == entries

    # The other shop sees none of it.
    theirs = (await other.get(f"{T}/customers")).json()
    assert not {"C-1", "C-2"} & {c["code"] for c in theirs}
    assert await _count(db, seeded[1]["tenant_id"], "ledger_entries") == 0


async def test_an_opening_due_can_be_collected(shops):
    (client, _), db, seeded = shops
    tenant = seeded[0]["tenant_id"]
    await _send(client, await _file(client, customers=[_party("C-9", "Karim", due=300)]))
    invoice = await db.fetchrow(
        "SELECT id, customer_id FROM tenant_data.invoices WHERE tenant_id = $1 AND is_opening", tenant)
    paid = await client.post(f"{T}/customers/collections", json={
        "customer_id": str(invoice["customer_id"]), "invoice_id": str(invoice["id"]),
        "amount": "100", "payment_method": "cash", "request_id": str(uuid4()),
    })
    assert paid.status_code == 201, paid.text
    mine = next(c for c in (await client.get(f"{T}/customers")).json() if c["code"] == "C-9")
    assert float(mine["total_due"]) == 200 and float(mine["opening_due"]) == 300
    assert await check_shop(db, tenant) == []


async def test_one_bad_row_saves_nothing(shops):
    (client, _), db, seeded = shops
    tenant = seeded[0]["tenant_id"]
    before = await _count(db, tenant, "products")
    data = await _file(
        client,
        [
            _product("OK-1", stock=1),
            _product("BAD-1", buy=None, stock=2),  # stock without a buying price
            _product("BAD-2", stock=1.5),  # pieces do not come in halves
            _product("OK-1"),  # the same SKU twice
            _product("BAD-3", branch="Nowhere", stock=1),
        ],
        [_party("C-1", bin_="123", due=5)],
        [_party("S-1", name=None)],
    )
    for dry_run, status in ((True, 200), (False, 422)):
        body = await _send(client, data, dry_run=dry_run, expected=status)
        report = body if dry_run else body["detail"]
        # Row 1 is the header and row 2 the example.
        found = {(e["sheet"], e["row"], e["column"].split(" / ")[0]) for e in report["errors"]}
        assert found == {
            ("Products", 4, "Buying price"),
            ("Products", 5, "Opening stock"),
            ("Products", 6, "SKU"),
            ("Products", 7, "Branch"),
            ("Customers", 3, "BIN"),
            ("Suppliers", 3, "Name (English)"),
        }
    assert await _count(db, tenant, "products") == before
    assert await _count(db, tenant, "customers") == await _count(db, tenant, "suppliers") == 0


async def test_phones_barcodes_and_bangla_digits(shops):
    (client, _), db, seeded = shops
    tenant = seeded[0]["tenant_id"]
    bad = await _file(client, [_product("B-1", barcode="8.9E+12")])
    report = await _send(client, bad, dry_run=True)
    assert [e["column"].split(" / ")[0] for e in report["errors"]] == ["Barcode"]
    assert "text" in report["errors"][0]["message"]

    data = await _file(
        client,
        [_product("B-2", barcode=8901234567890, buy="১০", stock="৪")],
        [_party("C-1", phone=1712345678, bin_="০০০১২৩৪৫৬-০১০১"), _party("C-2", phone="০১৮১২৩৪৫৬৭৮")],
    )
    await _send(client, data)
    assert await db.fetchval(
        "SELECT barcode FROM tenant_data.products WHERE tenant_id = $1 AND sku = 'B-2'", tenant
    ) == "8901234567890"
    rows = await db.fetch(
        "SELECT phone, bin FROM tenant_data.customers WHERE tenant_id = $1 ORDER BY code", tenant)
    assert [r["phone"] for r in rows] == ["01712345678", "01812345678"]
    assert rows[0]["bin"] == "0001234560101"

    # The barcode is taken now.
    report = await _send(client, await _file(client, [_product("B-3", barcode="8901234567890")]), dry_run=True)
    assert [e["column"].split(" / ")[0] for e in report["errors"]] == ["Barcode"]


async def test_what_is_not_the_template_is_refused(shops):
    (client, _), _db, _ = shops
    await _send(client, b"sku,name\n", expected=422, name="shop.csv")
    await _send(client, b"not a workbook", expected=422)
    await _send(client, b"0" * (1024 * 1024 + 1), expected=413)
    too_many = await _file(client, customers=[_party(f"C-{i}") for i in range(2001)])
    await _send(client, too_many, dry_run=True, expected=422)


async def test_a_cashier_may_not_import(shops):
    (client, _), db, seeded = shops
    await db.execute(
        "UPDATE tenant_data.staff SET role = 'cashier' WHERE id = $1", seeded[0]["staff_id"])
    login = await client.post(
        f"{T}/auth/login", json={"username": seeded[0]["username"], "password": seeded[0]["password"]})
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    assert (await client.get(f"{T}/import/template", headers=headers)).status_code == 403
    res = await client.post(f"{T}/import", headers=headers, files={"file": ("a.xlsx", b"x", XLSX)})
    assert res.status_code == 403
