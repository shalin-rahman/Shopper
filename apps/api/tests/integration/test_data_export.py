"""The admin downloads everything the shop owns, and nothing of another shop."""

from __future__ import annotations

import csv
import io
import json
import os
import zipfile
from uuid import uuid4

import pytest

from services.migration_service import TENANT_EXPORT_TABLES
from services.shop_export import is_secret
from tests.integration.test_pos_e2e import live_settings  # noqa: F401  (fixture)
from tests.integration.test_sale_integrity import _product, shop  # noqa: F401  (fixture)

pytestmark = pytest.mark.skipif(
    not (os.getenv("INTEGRATION_TEST") == "1" and os.getenv("MIGRATE_DATABASE_URL") and os.getenv("DATABASE_URL")),
    reason="Set INTEGRATION_TEST=1, MIGRATE_DATABASE_URL and DATABASE_URL",
)

URL = "/v1/tenant/settings/data-export"


def _table(archive: zipfile.ZipFile, name: str) -> list[dict]:
    return list(csv.DictReader(io.StringIO(archive.read(f"{name}.csv").decode("utf-8-sig"), newline="")))


async def test_the_shop_downloads_its_own_data_only(shop):  # noqa: F811
    client, db, tenant_id = shop
    await _product(client, "=1+1")
    await db.execute(
        "UPDATE platform.tenant_settings SET bkash_password = 'GATEWAY-SECRET' WHERE tenant_id = $1", tenant_id)
    await db.execute(
        "INSERT INTO tenant_data.audit_log (tenant_id, table_name, record_id, action, old_values, new_values, changed_by)"
        " VALUES ($1, 'tenant_data.staff', $1, 'UPDATE', '{}', '{\"password_hash\": \"OLD-HASH\", \"name\": \"x\"}', 'system')",
        tenant_id)
    expense = uuid4()
    category = await db.fetchval(
        "INSERT INTO tenant_data.expense_categories (tenant_id, name_en, name_bn) VALUES ($1, 'Zz', 'Zz') RETURNING id",
        tenant_id)
    await db.execute(
        "INSERT INTO tenant_data.expenses (id, tenant_id, category_id, amount) VALUES ($1, $2, $3, 10)",
        expense, tenant_id, category)
    await db.execute(
        "INSERT INTO tenant_data.expense_receipts (expense_id, tenant_id, mime, data) VALUES ($1, $2, 'image/png', $3)",
        expense, tenant_id, b"photo")
    other = await db.fetchval(
        "INSERT INTO platform.tenants (subdomain, display_name_en, display_name_bn, status)"
        " VALUES ($1, 'O', 'O', 'active') RETURNING id", f"o{uuid4().hex[:8]}")
    try:
        await db.execute(
            "INSERT INTO tenant_data.customers (tenant_id, code, name_en, name_bn) VALUES ($1, 'X', 'NOT-OURS', 'NOT-OURS')", other)
        got = await client.get(URL)
        assert got.status_code == 200, got.text
        assert got.headers["content-type"] == "application/zip"
        assert got.headers["cache-control"] == "no-store"
        archive = zipfile.ZipFile(io.BytesIO(got.content))

        for name in TENANT_EXPORT_TABLES:
            rows = _table(archive, name)
            assert {r["tenant_id"] for r in rows} <= {str(tenant_id)}, name
            assert len(rows) >= await db.fetchval(
                f"SELECT count(*) FROM tenant_data.{name} WHERE tenant_id = $1", tenant_id
            ) - (name == "audit_log"), name
            assert not [c for c in (rows[0] if rows else ()) if is_secret(c)], name
        everything = b"".join(archive.read(n) for n in archive.namelist())
        for secret in (b"NOT-OURS", b"GATEWAY-SECRET", b"OLD-HASH", b"$2b$"):
            assert secret not in everything
        assert [p["sku"] for p in _table(archive, "products") if p["sku"].endswith("=1+1")] == ["'=1+1"]
        assert len(_table(archive, "tenant_settings")) == 1
        assert archive.read(f"expense_receipts/{expense}.png") == b"photo"
    finally:
        await db.execute("DELETE FROM tenant_data.customers WHERE tenant_id = $1", other)
        await db.execute("DELETE FROM platform.tenants WHERE id = $1", other)

    line = await db.fetchrow(
        "SELECT new_values, changed_by FROM tenant_data.audit_log WHERE tenant_id = $1 AND new_values ? 'data_downloaded'",
        tenant_id)
    assert json.loads(line["new_values"]) == {"data_downloaded": True}
    assert line["changed_by"] not in (None, "system")


async def test_one_download_at_a_time(shop):  # noqa: F811
    client, db, tenant_id = shop
    async with db.transaction():
        await db.execute("SELECT pg_advisory_xact_lock(hashtextextended($1, 0))", f"shop-export:{tenant_id}")
        assert (await client.get(URL)).status_code == 409
    assert (await client.get(URL)).status_code == 200
