from __future__ import annotations

import base64
import logging
import tempfile
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, AsyncIterator
from uuid import UUID

import asyncpg
from yarl import URL

from core.config import get_settings

logger = logging.getLogger(__name__)

# What the export holds, parents first.
TENANT_EXPORT_TABLES: tuple[str, ...] = (
    "branches",
    "staff",
    "shifts",
    "customers",
    "product_categories",
    "products",
    "product_packs",
    "stock_levels",
    "stock_transactions",
    "stock_counts",
    "stock_count_lines",
    "cost_layers",
    "suppliers",
    "purchase_orders",
    "po_lines",
    "purchase_receipts",
    "purchase_receipt_lines",
    "supplier_payments",
    "debit_notes",
    "invoices",
    "invoice_lines",
    "serial_numbers",
    "serial_events",
    "invoice_counters",
    "quotations",
    "quotation_counters",
    "vat_deductions",
    "vat_deduction_counters",
    "storefront_orders",
    "payments",
    "credit_notes",
    "credit_note_lines",
    "payment_refunds",
    "customer_collections",
    "invoice_settlements",
    "invoice_advances",
    "invoice_refunds",
    "expense_categories",
    "expense_templates",
    "expenses",
    "expense_receipts",
    "accounts",
    "account_transfers",
    "bank_accounts",
    "vat_sales_register_lines",
    "ledger_entries",
    "audit_log",
)


def find_database_dir() -> Path | None:
    """The folder with init/ and migrations/: next to apps/ in the repository and the
    Render image, /app/database (a mount) in the Compose image."""
    for parent in Path(__file__).resolve().parents:
        candidate = parent / "database"
        if (candidate / "init" / "01_schema_rls.sql").is_file():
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
            # An earlier, failed try may have left older settings here.
            await conn.execute("DELETE FROM platform.tenant_settings WHERE tenant_id = $1", tenant_row["id"])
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


@asynccontextmanager
async def admin_connection(db_name: str) -> AsyncIterator[asyncpg.Connection]:
    conn = await asyncpg.connect(_target_admin_dsn(db_name))
    try:
        yield conn
    finally:
        await conn.close()


class CopyRefused(Exception):
    """The copy was stopped and the target database is unchanged."""


async def _copy_table(source: asyncpg.Connection, target: asyncpg.Connection, table: str, tenant_id: UUID) -> int:
    columns = [
        r["attname"]
        for r in await source.fetch(
            """
            SELECT attname FROM pg_attribute
             WHERE attrelid = $1::regclass AND attnum > 0 AND NOT attisdropped AND attgenerated = ''
             ORDER BY attnum
            """,
            f"tenant_data.{table}",
        )
    ]
    names = ", ".join(f'"{c}"' for c in columns)
    # PostgreSQL's own text format keeps every value exact, whatever its type.
    with tempfile.SpooledTemporaryFile(max_size=16 * 1024 * 1024) as rows:
        await source.copy_from_query(
            f"SELECT {names} FROM tenant_data.{table} WHERE tenant_id = $1", tenant_id, output=rows
        )
        rows.seek(0)
        await target.copy_to_table(table, schema_name="tenant_data", columns=columns, source=rows)
    count = f"SELECT count(*) FROM tenant_data.{table} WHERE tenant_id = $1"
    expected, copied = await source.fetchval(count, tenant_id), await target.fetchval(count, tenant_id)
    if expected != copied:
        raise CopyRefused(f"{table}: {copied} of {expected} rows were copied")
    return copied


async def copy_tenant_rows(source: asyncpg.Connection, tenant_id: UUID, target_db_name: str) -> dict[str, int]:
    """Copy all of a shop's rows into its own, prepared database, in one transaction there.

    The caller opens the source transaction and locks the tenant row. Both roles must see
    past row-level security. Returns the number of rows per table.
    """
    from services.tenant_delete import child_first_tables

    # A role that row-level security would filter gets an error, not a false "no rows".
    await source.execute("SET LOCAL row_security = off")
    tables = [*reversed(await child_first_tables(source)), "audit_log"]
    copied: dict[str, int] = {}
    async with admin_connection(target_db_name) as target:
        async with target.transaction():
            await target.execute("SET LOCAL row_security = off")
            for table in tables:
                if await target.fetchval(
                    f"SELECT EXISTS (SELECT 1 FROM tenant_data.{table} WHERE tenant_id = $1)", tenant_id
                ):
                    raise CopyRefused(f"{target_db_name} already has {table} rows of this shop")
            # The rows already hold what the triggers would add (stock, ledger, audit chain).
            for table in tables:
                await target.execute(f"ALTER TABLE tenant_data.{table} DISABLE TRIGGER USER")
            for table in tables:
                copied[table] = await _copy_table(source, target, table, tenant_id)
            for table in tables:
                await target.execute(f"ALTER TABLE tenant_data.{table} ENABLE TRIGGER USER")
            # New audit rows must sort after the copied ones.
            await target.execute(
                "SELECT setval('tenant_data.audit_log_chain_seq', "
                "(SELECT COALESCE(max(chain_seq), 0) + 1 FROM tenant_data.audit_log), false)"
            )
    logger.info("Copied shop %s to %s: %s rows", tenant_id, target_db_name, sum(copied.values()))
    return copied


async def export_tenant_rows(conn: asyncpg.Connection, tenant_id: UUID) -> dict[str, list[dict[str, Any]]]:
    return {
        table: [
            # The export is JSON, so bytes (receipt photos) go as base64.
            {k: base64.b64encode(v).decode("ascii") if isinstance(v, bytes) else v for k, v in r.items()}
            for r in await conn.fetch(f"SELECT * FROM tenant_data.{table} WHERE tenant_id = $1", tenant_id)
        ]
        for table in TENANT_EXPORT_TABLES
    }
