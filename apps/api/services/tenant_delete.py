"""Delete a shop and every row it owns. Run as a role that bypasses RLS."""

from __future__ import annotations

from uuid import UUID

import asyncpg

PLATFORM_CHILD_TABLES = ("subscriptions", "tenant_settings", "error_reports", "login_attempts")


async def child_first_tables(conn: asyncpg.Connection) -> list[str]:
    """tenant_data tables with a tenant_id, ordered so children come before parents."""
    tables = [
        r["table_name"]
        for r in await conn.fetch(
            """
            SELECT c.table_name FROM information_schema.columns c
              JOIN information_schema.tables t
                ON t.table_schema = c.table_schema AND t.table_name = c.table_name
             WHERE c.table_schema = 'tenant_data' AND c.column_name = 'tenant_id'
               AND t.table_type = 'BASE TABLE' AND c.table_name <> 'audit_log'
             ORDER BY c.table_name
            """
        )
    ]
    edges = await conn.fetch(
        """
        SELECT DISTINCT c.relname AS child, p.relname AS parent
          FROM pg_constraint con
          JOIN pg_class c ON c.oid = con.conrelid
          JOIN pg_class p ON p.oid = con.confrelid
          JOIN pg_namespace n ON n.oid = c.relnamespace
          JOIN pg_namespace pn ON pn.oid = p.relnamespace
         WHERE con.contype = 'f' AND n.nspname = 'tenant_data' AND pn.nspname = 'tenant_data'
           AND c.oid <> p.oid
        """
    )
    children: dict[str, set[str]] = {t: set() for t in tables}
    for e in edges:
        if e["parent"] in children and e["child"] in children:
            children[e["parent"]].add(e["child"])
    # A table is deleted once every table that points at it is already gone.
    ordered: list[str] = []
    remaining = set(tables)
    while remaining:
        ready = sorted(t for t in remaining if not (children[t] & remaining))
        if not ready:
            raise RuntimeError(f"FK cycle among {sorted(remaining)}")
        ordered.extend(ready)
        remaining -= set(ready)
    return ordered


async def delete_tenant_rows(conn: asyncpg.Connection, tenant_id: UUID) -> None:
    """Delete the tenant's rows, audit_log last, then the tenant. Caller opens the transaction."""
    for table in await child_first_tables(conn):
        await conn.execute(f"DELETE FROM tenant_data.{table} WHERE tenant_id = $1", tenant_id)
    # Deleting audited rows writes audit_log rows, so it goes after them.
    await conn.execute("DELETE FROM tenant_data.audit_log WHERE tenant_id = $1", tenant_id)
    # platform.billing_transactions stays: its shop id is set to NULL and the shop code is kept (U15).
    for table in PLATFORM_CHILD_TABLES:
        await conn.execute(f"DELETE FROM platform.{table} WHERE tenant_id = $1", tenant_id)
    await conn.execute("DELETE FROM platform.tenants WHERE id = $1", tenant_id)
