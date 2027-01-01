"""A shop with sales moves to its own database: every row arrives once, and the shop works there."""

from __future__ import annotations

import asyncio
import base64
import os
import subprocess
import sys
from pathlib import Path
from uuid import uuid4

import asyncpg
import pytest
from cryptography.fernet import Fernet

from services import secrets_box
from services.migration_service import TENANT_EXPORT_TABLES, _target_admin_dsn, find_database_dir
from services.tenant_delete import child_first_tables
from tests.integration.test_invoice_money import _collect, _customer
from tests.integration.test_reports_and_admin import (
    ADMIN_API_KEY,
    _client,
    _create_and_issue_invoice,
    _create_product,
    _login,
    _seeded_app,
    live_settings,  # noqa: F401  (fixture)
)

pytestmark = pytest.mark.skipif(
    not (
        os.getenv("INTEGRATION_TEST") == "1"
        and os.getenv("MIGRATE_DATABASE_URL")
        and os.getenv("DATABASE_URL")
    ),
    reason="Set INTEGRATION_TEST=1, MIGRATE_DATABASE_URL and DATABASE_URL to move a shop",
)

KEY = {"X-Shopper-Admin-Key": ADMIN_API_KEY}


async def _script(*args, name="check_books.py", **env) -> subprocess.CompletedProcess:
    """A script of scripts/, run as on a server."""
    return await asyncio.to_thread(
        subprocess.run, [sys.executable, f"scripts/{name}", *args], cwd=Path(__file__).resolve().parents[2],
        env={**os.environ, **env}, capture_output=True, text=True,
    )


async def _rows(conn, tables, tenant_id) -> dict[str, list[str]]:
    return {
        t: [
            r["row"]
            for r in await conn.fetch(
                f'SELECT to_jsonb(t)::text AS "row" FROM tenant_data.{t} t WHERE tenant_id = $1 ORDER BY 1', tenant_id
            )
        ]
        for t in tables
    }


@pytest.mark.asyncio
async def test_a_shop_with_sales_moves_whole_and_keeps_working(live_settings):  # noqa: F811
    db_name = f"shopper_verify_{uuid4().hex[:8]}"
    async with _seeded_app(count=2) as (app, [shop, other], dsn):
        tid = shop["tenant_id"]
        main = await asyncpg.connect(dsn)
        own = None
        try:
            await main.execute("SELECT tenant_data.provision_system_accounts($1)", tid)
            async with _client(app, shop["subdomain"]) as client, _client(app, None) as admin:

                async def set_status(status):
                    done = await admin.patch(f"/v1/admin/tenants/{tid}/status", json={"status": status}, headers=KEY)
                    assert done.status_code == 200, done.text

                async def provision():
                    return await admin.post(
                        "/v1/admin/tenants/provision-db",
                        json={"tenant_id": str(tid), "database_name": db_name},
                        headers=KEY,
                    )

                auth = await _login(client, shop["username"], shop["password"])
                product = await _create_product(client, auth, stock=10)
                invoice = await _create_and_issue_invoice(client, auth, product, qty=2)
                paid = await client.post(
                    f"/v1/tenant/invoices/{invoice['id']}/payments",
                    json={"amount": "50.00", "payment_method": "cash", "request_id": str(uuid4())},
                    headers=auth,
                )
                assert paid.status_code in (200, 201), paid.text
                client.headers.update(auth)
                credit = await client.post(
                    "/v1/tenant/invoices",
                    json={
                        "invoice_no": f"CR-{uuid4().hex[:8]}",
                        "customer_id": (customer := await _customer(client, "MOVE-1")),
                        "lines": [{"product_id": product, "description": "A", "qty": "1", "unit_price": "100"}],
                    },
                )
                assert credit.status_code == 201, credit.text
                credit_id = credit.json()["id"]
                assert (await client.post(f"/v1/tenant/invoices/{credit_id}/issue")).status_code == 200
                # A trigger adds its ledger lines to the account balances; the copy must not add them a second time.
                collected = await _collect(client, customer, credit_id, "40.00")
                assert collected.status_code == 201, collected.text

                # A receipt photo is bytes, which the move and the export must carry.
                photo = b"\xff\xd8\xff\xe0\x00\t\n\\photo\xff\xd9"
                category = await main.fetchval(
                    "INSERT INTO tenant_data.expense_categories (tenant_id, name_en, name_bn)"
                    " VALUES ($1, 'Rent', 'Rent') RETURNING id", tid)
                spent = await client.post("/v1/tenant/expenses", json={"category_id": str(category), "amount": "5"})
                assert spent.status_code == 201, spent.text
                sent = await client.put(
                    f"/v1/tenant/expenses/{spent.json()['id']}/receipt", files={"file": ("r.jpg", photo)})
                assert sent.status_code == 204, sent.text

                # Saved before SECRETS_KEY, so the move copies it as plain text.
                assert await main.fetchval(
                    "UPDATE platform.tenant_settings SET bkash_password = 'old-plain' WHERE tenant_id = $1 RETURNING 1", tid)

                refused = await provision()
                assert refused.status_code == 409, refused.text

                await set_status("suspended")
                tables = [*await child_first_tables(main), "audit_log"]
                assert set(tables) == set(TENANT_EXPORT_TABLES), "add new tables to TENANT_EXPORT_TABLES"
                before = await _rows(main, tables, tid)
                for table in ("products", "invoices", "customer_collections", "invoice_settlements", "expense_receipts", "stock_transactions", "ledger_entries", "audit_log"):
                    assert before[table], table

                moved = await provision()
                assert moved.status_code == 200, moved.text
                assert moved.json()["copied_rows"] == {t: len(r) for t, r in before.items()}
                own = await asyncpg.connect(_target_admin_dsn(db_name))
                assert await _rows(own, tables, tid) == before

                # Gateway secrets are encrypted in both copies; one that cannot be read does not stop the other.
                key = Fernet.generate_key().decode()
                secret = "SELECT bkash_password FROM platform.tenant_settings WHERE tenant_id = $1"
                change = "UPDATE platform.tenant_settings SET bkash_password = $2 WHERE tenant_id = $1"
                encrypt = {"name": "encrypt_secrets.py", "SECRETS_KEY": key, "MIGRATE_DATABASE_URL": dsn}
                assert [await c.fetchval(secret, tid) for c in (main, own)] == ["old-plain"] * 2
                done = await _script("--shop", shop["subdomain"], **encrypt)
                assert done.returncode == 0 and "values encrypted: 2" in done.stdout, done.stderr
                assert "old-plain" not in done.stdout + done.stderr
                for conn in (main, own):
                    assert secrets_box.reveal(await conn.fetchval(secret, tid), key) == "old-plain"
                foreign = secrets_box.seal("kept", Fernet.generate_key().decode())
                await main.execute(change, tid, foreign)
                await own.execute(change, tid, "old-plain")
                done = await _script("--shop", shop["subdomain"], **encrypt)
                assert done.returncode == 1 and "(shared database): left as it is" in done.stderr, done.stderr
                assert await main.fetchval(secret, tid) == foreign
                assert secrets_box.reveal(await own.fetchval(secret, tid), key) == "old-plain"
                for conn in (main, own):
                    await conn.execute(change, tid, None)

                # Nothing is copied twice, and the shop cannot be moved again.
                again = await admin.post(
                    "/v1/admin/tenants/migrate", json={"tenant_id": str(tid), "target_db": db_name}, headers=KEY
                )
                assert again.status_code == 409, again.text
                assert (await provision()).status_code == 409

                await set_status("active")
                auth = await _login(client, shop["username"], shop["password"])
                await _create_and_issue_invoice(client, auth, product, qty=1)
                count = "SELECT count(*) FROM tenant_data.invoices WHERE tenant_id = $1"
                assert (await own.fetchval(count, tid), await main.fetchval(count, tid)) == (3, 2)
                # The triggers are on again, and the audit chain goes on from the copied rows.
                assert len((await _rows(own, ["audit_log"], tid))["audit_log"]) > len(before["audit_log"])
                assert await own.fetchval(
                    "SELECT count(*) - count(DISTINCT chain_seq) FROM tenant_data.audit_log WHERE tenant_id = $1", tid
                ) == 0

                # The books are checked where the shop works. Its old rows in the shared database count no more.
                spoil = (
                    "UPDATE tenant_data.accounts SET current_balance = current_balance + 1"
                    " WHERE tenant_id = $1 AND code = '1000'"
                )
                await main.execute(spoil, tid)
                books = await _script("--shop", shop["subdomain"])
                assert (books.returncode, books.stderr) == (0, ""), books.stdout
                await own.execute(spoil, tid)
                books = await _script("--shop", shop["subdomain"])
                assert books.returncode == 1 and "stored balance of 1000" in books.stdout, books.stderr

                # The marketplace shows the shop's new price once, not its old row in the shared database.
                for conn, price in ((main, "100"), (own, "123")):
                    await conn.execute(
                        "UPDATE tenant_data.products SET marketplace_enabled = true, sell_price = $2::text::numeric "
                        "WHERE id = $1::text::uuid",
                        product,
                        price,
                    )

                async def search():
                    found = await admin.get("/v1/marketplace/search?limit=200")
                    assert found.status_code == 200, found.text
                    return [
                        float(p["sell_price"])
                        for p in found.json()["products"]
                        if p["tenant_subdomain"] == shop["subdomain"]
                    ]

                assert await search() == [123.0]

                # Pages run over both databases without a gap or a repeat.
                async with _client(app, other["subdomain"]) as neighbour:
                    neighbour_auth = await _login(neighbour, other["username"], other["password"])
                    second = await _create_product(neighbour, neighbour_auth)
                await main.execute(
                    "UPDATE tenant_data.products SET marketplace_enabled = true WHERE id = $1::text::uuid", second
                )
                everything = (await admin.get("/v1/marketplace/search?limit=200")).json()
                paged = [
                    p["id"]
                    for i in range(everything["total"])
                    for p in (await admin.get(f"/v1/marketplace/search?limit=1&offset={i}")).json()["products"]
                ]
                assert paged == [p["id"] for p in everything["products"]]
                assert {product, second} <= set(paged)
                await set_status("suspended")
                assert await search() == []
                await set_status("active")

                # A release updates the shop's own database too, with psql and without it.
                last = "SELECT max(version) FROM platform.schema_migrations"
                newest = await own.fetchval(last)
                for path in (os.environ["PATH"], ""):
                    await own.execute("DELETE FROM platform.schema_migrations WHERE version = $1", newest)
                    done = await asyncio.to_thread(
                        subprocess.run,
                        [sys.executable, str(find_database_dir() / "run_migrations.py")],
                        env={**os.environ, "PATH": path, "MIGRATE_DATABASE_URL": dsn},
                        capture_output=True,
                        text=True,
                    )
                    assert done.returncode == 0, done.stderr
                    assert f"database {db_name}" in done.stdout
                    assert await own.fetchval(last) == newest

                export = await admin.get(f"/v1/admin/tenants/{tid}/export", headers=KEY)
                assert export.status_code == 200, export.text
                assert len(export.json()["data"]["invoices"]) == 3  # from the shop's own database
                assert base64.b64decode(export.json()["data"]["expense_receipts"][0]["data"]) == photo

                # A shop whose database is gone is left out; the others are still found.
                await own.close()
                await main.execute(f'DROP DATABASE "{db_name}" WITH (FORCE)')
                assert await search() == []
                left = (await admin.get("/v1/marketplace/search?limit=200")).json()["products"]
                assert second in [p["id"] for p in left]

                # Such a shop cannot be checked, and the others still are.
                await main.execute(spoil, other["tenant_id"])
                books = await _script()
                assert books.returncode == 2
                assert f"{shop['subdomain']} (own database): not checked" in books.stderr
                assert f"{other['subdomain']}: stored balance of 1000" in books.stdout
        finally:
            if own and not own.is_closed():
                await own.close()
            await main.execute(f'DROP DATABASE IF EXISTS "{db_name}" WITH (FORCE)')
            await main.close()
