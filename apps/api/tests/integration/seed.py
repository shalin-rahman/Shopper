"""Seed and drop a throwaway tenant for API flow tests on the scratch database."""

from __future__ import annotations

import uuid

import asyncpg

from routers.auth import pwd_context
from services.tenant_delete import delete_tenant_rows

ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "password-e2e"


async def seed_demo(migrate_dsn: str) -> dict:
    """Create an active tenant with settings, a main branch, an admin user and the accounts."""
    subdomain = f"e2e{uuid.uuid4().hex[:6]}"
    conn = await asyncpg.connect(migrate_dsn)
    try:
        async with conn.transaction():
            tenant_id = await conn.fetchval(
                """
                INSERT INTO platform.tenants (subdomain, display_name_en, display_name_bn, status)
                VALUES ($1, $2, $2, 'active') RETURNING id
                """,
                subdomain,
                f"E2E {subdomain}",
            )
            await conn.execute(
                "INSERT INTO platform.tenant_settings (tenant_id) VALUES ($1)", tenant_id
            )
            branch_id = await conn.fetchval(
                """
                INSERT INTO tenant_data.branches (tenant_id, name, code, is_main)
                VALUES ($1, 'Main', 'MAIN', true) RETURNING id
                """,
                tenant_id,
            )
            staff_id = await conn.fetchval(
                """
                INSERT INTO tenant_data.staff (tenant_id, username, password_hash, full_name, role, branch_id)
                VALUES ($1, $2, $3, 'E2E Admin', 'admin', $4) RETURNING id
                """,
                tenant_id,
                ADMIN_USERNAME,
                pwd_context.hash(ADMIN_PASSWORD),
                branch_id,
            )
            await conn.execute("SELECT tenant_data.provision_system_accounts($1)", tenant_id)
    finally:
        await conn.close()
    return {
        "tenant_id": tenant_id,
        "subdomain": subdomain,
        "branch_id": branch_id,
        "staff_id": staff_id,
        "username": ADMIN_USERNAME,
        "password": ADMIN_PASSWORD,
    }



async def drop_tenant(migrate_dsn: str, tenant_id: uuid.UUID) -> None:
    """Delete the tenant's rows, children before parents, audit_log last, then the tenant."""
    conn = await asyncpg.connect(migrate_dsn)
    try:
        async with conn.transaction():
            await delete_tenant_rows(conn, tenant_id)
    finally:
        await conn.close()
