from __future__ import annotations

import logging
from pathlib import Path
from typing import Any
from uuid import UUID

import asyncpg
from yarl import URL

from core.config import get_settings
from core.db import get_tenant_pool

logger = logging.getLogger(__name__)

# Ordered to satisfy foreign key constraints during export and dedicated-DB migration.
TENANT_EXPORT_TABLES: tuple[str, ...] = (
    "branches",
    "staff",
    "customers",
    "product_categories",
    "products",
    "stock_levels",
    "stock_transactions",
    "inventory_transfers",
    "cost_layers",
    "suppliers",
    "purchase_orders",
    "po_lines",
    "supplier_payments",
    "debit_notes",
    "invoices",
    "invoice_lines",
    "payments",
    "credit_notes",
    "credit_note_lines",
    "payment_refunds",
    "customer_collections",
    "invoice_settlements",
    "invoice_refunds",
    "expense_categories",
    "expenses",
    "accounts",
    "account_transfers",
    "vat_sales_register_lines",
    "ledger_entries",
    "audit_log",
)


def find_database_dir() -> Path | None:
    candidates = [
        Path(__file__).resolve().parents[3] / "database",
        Path("/app/database"),
        Path("/database"),
    ]
    for candidate in candidates:
        if candidate.is_dir():
            return candidate
    return None


def _target_admin_dsn(db_name: str) -> str:
    settings = get_settings()
    base = settings.migrate_database_url or settings.database_url
    url = URL(settings.normalize_dsn(base))
    return str(url.with_path(f"/{db_name}"))


async def bootstrap_dedicated_database(
    db_name: str,
    tenant_row: asyncpg.Record | dict[str, Any],
    settings_row: asyncpg.Record | dict[str, Any] | None = None,
) -> list[str]:
    """
    Applies base schema and migrations to a freshly created dedicated tenant DB,
    then upserts the tenant registry & settings rows so tenant transactions succeed.
    """
    db_dir = find_database_dir()
    applied: list[str] = []
    conn = await asyncpg.connect(_target_admin_dsn(db_name))
    try:
        has_tenants_table = await conn.fetchval(
            "SELECT to_regclass('platform.tenants') IS NOT NULL"
        )
        if not has_tenants_table and db_dir is not None:
            init_sql_path = db_dir / "init" / "01_schema_rls.sql"
            if init_sql_path.exists():
                await conn.execute(init_sql_path.read_text(encoding="utf-8"))
                applied.append("init/01_schema_rls.sql")

        await conn.execute(
            """
            CREATE TABLE IF NOT EXISTS platform.schema_migrations (
                version TEXT PRIMARY KEY,
                applied_at TIMESTAMPTZ NOT NULL DEFAULT now()
            );
            """
        )

        if db_dir is not None and (db_dir / "migrations").is_dir():
            for path in sorted((db_dir / "migrations").glob("*.sql")):
                version = path.name
                already = await conn.fetchval(
                    "SELECT 1 FROM platform.schema_migrations WHERE version = $1",
                    version,
                )
                if already:
                    continue
                await conn.execute(path.read_text(encoding="utf-8"))
                await conn.execute(
                    "INSERT INTO platform.schema_migrations (version) VALUES ($1) ON CONFLICT DO NOTHING",
                    version,
                )
                applied.append(version)

        await conn.execute(
            """
            INSERT INTO platform.tenants (
                id, subdomain, display_name_en, display_name_bn, status, dedicated_database_name
            ) VALUES ($1, $2, $3, $4, $5, $6)
            ON CONFLICT (id) DO UPDATE SET
                subdomain = EXCLUDED.subdomain,
                display_name_en = EXCLUDED.display_name_en,
                display_name_bn = EXCLUDED.display_name_bn,
                status = EXCLUDED.status,
                dedicated_database_name = EXCLUDED.dedicated_database_name,
                updated_at = now()
            """,
            tenant_row["id"],
            str(tenant_row["subdomain"]),
            tenant_row["display_name_en"],
            tenant_row["display_name_bn"],
            tenant_row["status"],
            db_name,
        )

        if settings_row is not None:
            cols = list(settings_row.keys())
            col_names = ", ".join(cols)
            placeholders = ", ".join(f"${i + 1}" for i in range(len(cols)))
            await conn.execute(
                f"INSERT INTO platform.tenant_settings ({col_names}) VALUES ({placeholders}) ON CONFLICT (tenant_id) DO NOTHING",
                *[settings_row[c] for c in cols],
            )
    finally:
        await conn.close()

    return applied


async def migrate_to_dedicated(
    request,
    tenant_id: UUID,
    source_db_name: str | None,
    target_db_name: str,
):
    """
    Moves all data for a specific tenant from one database to another.
    """
    source_pool = await get_tenant_pool(request, source_db_name)
    target_pool = await get_tenant_pool(request, target_db_name)

    async with source_pool.acquire() as source_conn:
        async with target_pool.acquire() as target_conn:
            async with source_conn.transaction():
                async with target_conn.transaction():
                    for table in TENANT_EXPORT_TABLES:
                        logger.info("Migrating table %s for tenant %s", table, tenant_id)
                        rows = await source_conn.fetch(
                            f"SELECT * FROM tenant_data.{table} WHERE tenant_id = $1",
                            tenant_id,
                        )
                        if not rows:
                            continue

                        columns = list(rows[0].keys())
                        col_names = ", ".join(columns)
                        placeholders = ", ".join(f"${i + 1}" for i in range(len(columns)))
                        insert_query = (
                            f"INSERT INTO tenant_data.{table} ({col_names}) "
                            f"VALUES ({placeholders}) ON CONFLICT DO NOTHING"
                        )
                        for row in rows:
                            await target_conn.execute(insert_query, *row.values())

    logger.info("Successfully migrated tenant %s to %s", tenant_id, target_db_name)
    return True
