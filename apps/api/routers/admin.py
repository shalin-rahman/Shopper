"""Platform Super Admin (shopper_migrate bypasses RLS). Guard with SHOPPER_ADMIN_API_KEY."""

from __future__ import annotations

import hmac
import logging
import re
from datetime import datetime, timedelta
from typing import Annotated, Any, Literal
from uuid import UUID

import asyncpg
import jwt
from fastapi import APIRouter, Depends, Header, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from core.clock import SHOP_TZ
from core.config import Settings
from core.dependencies import SettingsDep, auth_scheme, decode_token
from core.storefront_url import tenant_storefront_url
from core.superuser import SUPERUSER_ROLE, is_superuser_login
from core.tenant_context import TRANSACTING_TENANT_STATUSES
from services import login_limit

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/v1/admin", tags=["admin"])

# The approved terms keep a closed shop's data this long; the texts in en.json and bn.json say the number.
CLOSED_SHOP_DAYS = 90

_DB_NAME_RE = re.compile(r"^[a-z][a-z0-9_]{0,62}$")


class TenantStatusBody(BaseModel):
    status: Literal["pending", "active", "suspended", "deleted", "trialing", "past_due", "canceled", "refused"]


class ProvisionDedicatedDBBody(BaseModel):
    tenant_id: UUID
    database_name: str  # e.g., tenant_{subdomain}


class MigrateTenantBody(BaseModel):
    tenant_id: UUID
    source_db: str | None = None  # None for main DB
    target_db: str


def _require_admin(x_shopper_admin_key: str | None, settings: Settings) -> None:
    expected = (settings.shopper_admin_api_key or "").strip()
    if not expected:
        raise HTTPException(status_code=503, detail="Admin API disabled (set SHOPPER_ADMIN_API_KEY)")
    if not x_shopper_admin_key or not hmac.compare_digest(
        x_shopper_admin_key.encode(), expected.encode()
    ):
        raise HTTPException(status_code=401, detail="Invalid admin key")


def _is_superuser_token(token: str, settings: Settings) -> bool:
    try:
        payload = decode_token(token, settings)
    except jwt.PyJWTError:
        return False
    return payload.get("role") == SUPERUSER_ROLE and payload.get("scope") == "platform"


async def require_platform_admin(
    request: Request,
    settings: SettingsDep,
    credentials: HTTPAuthorizationCredentials | None = Depends(auth_scheme),
    x_shopper_admin_key: str | None = Header(default=None, alias="X-Shopper-Admin-Key"),
) -> None:
    """Allow the super user's platform token, or else the admin API key."""
    if credentials and _is_superuser_token(credentials.credentials, settings):
        return
    # No key, or no key configured: nothing was guessed, so nothing is counted.
    if not x_shopper_admin_key or not (settings.shopper_admin_api_key or "").strip():
        _require_admin(x_shopper_admin_key, settings)
    await login_limit.refuse_locked_key(request)
    try:
        _require_admin(x_shopper_admin_key, settings)
    except HTTPException:
        await login_limit.count_wrong_key(request)
        raise


PlatformAdminDep = Annotated[None, Depends(require_platform_admin)]


def require_platform_owner(
    settings: SettingsDep,
    credentials: HTTPAuthorizationCredentials | None = Depends(auth_scheme),
) -> str:
    """Only the super user's platform token; the admin key alone may not delete shops."""
    if credentials and _is_superuser_token(credentials.credentials, settings):
        return settings.superuser_username
    raise HTTPException(status_code=403, detail="Only the platform owner can delete shops")


PlatformOwnerDep = Annotated[str, Depends(require_platform_owner)]


class PlatformLoginBody(BaseModel):
    username: str = Field(max_length=128)
    password: str = Field(max_length=128)


@router.post("/login")
async def platform_login(request: Request, body: PlatformLoginBody, settings: SettingsDep):
    attempt = await login_limit.start(request, None, body.username)
    if not await run_in_threadpool(is_superuser_login, body.username, body.password, settings):
        raise HTTPException(status_code=401, detail="Invalid username or password")
    await attempt.succeeded()
    from routers.auth import create_access_token

    token = create_access_token(
        {"sub": settings.superuser_username, "role": SUPERUSER_ROLE, "scope": "platform"}
    )
    return {"access_token": token, "token_type": "bearer"}


def _database_name(raw: str) -> str:
    name = raw.strip().lower()
    if not _DB_NAME_RE.fullmatch(name):
        raise HTTPException(
            status_code=400,
            detail="database_name must match ^[a-z][a-z0-9_]{0,62}$",
        )
    return name


async def _movable_tenant(conn: asyncpg.Connection, tenant_id: UUID, lock: bool = False) -> asyncpg.Record:
    """The shop, if it is stopped: a sale made during the copy would stay behind."""
    # FOR UPDATE also waits for requests that are still writing rows of this shop.
    tenant = await conn.fetchrow(
        "SELECT * FROM platform.tenants WHERE id = $1" + (" FOR UPDATE" if lock else ""), tenant_id
    )
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")
    if tenant["status"] in TRANSACTING_TENANT_STATUSES:
        raise HTTPException(status_code=409, detail="Suspend the shop before moving its data")
    return tenant


@router.post("/tenants/provision-db")
async def provision_dedicated_db(
    request: Request,
    body: ProvisionDedicatedDBBody,
    _admin: PlatformAdminDep,
):
    pool = _migrate_pool(request)
    if pool is None:
        raise HTTPException(status_code=503, detail="Migrate database pool not configured")

    from services.migration_service import (
        CopyRefused,
        bootstrap_dedicated_database,
        copy_tenant_rows,
        find_database_dir,
    )

    db_name = _database_name(body.database_name)
    async with pool.acquire() as conn:
        tenant = await _movable_tenant(conn, body.tenant_id)
        if tenant["dedicated_database_name"]:
            raise HTTPException(status_code=409, detail="Shop already has its own database")
        if await conn.fetchval(
            "SELECT $1 = current_database() OR EXISTS "
            "(SELECT 1 FROM platform.tenants WHERE dedicated_database_name = $1)",
            db_name,
        ):
            raise HTTPException(status_code=409, detail="This database is already in use")
        tenant_settings = await conn.fetchrow(
            "SELECT * FROM platform.tenant_settings WHERE tenant_id = $1",
            body.tenant_id,
        )

        # Checked first, so a missing folder does not leave an empty database behind.
        if find_database_dir() is None:
            raise HTTPException(status_code=503, detail="Schema files (database/) not found")
        try:
            await conn.execute(f'CREATE DATABASE "{db_name}"')
        except asyncpg.exceptions.DuplicateDatabaseError:
            pass  # Left by an earlier try; the copy refuses a database with this shop's rows
        except asyncpg.exceptions.InsufficientPrivilegeError as exc:
            raise HTTPException(
                status_code=503,
                detail="The MIGRATE_DATABASE_URL role may not create databases; use the database owner",
            ) from exc

        applied = await bootstrap_dedicated_database(db_name, tenant, tenant_settings)

        # The shop switches only after every row is copied and counted.
        async with conn.transaction():
            await _movable_tenant(conn, body.tenant_id, lock=True)
            try:
                copied = await copy_tenant_rows(conn, body.tenant_id, db_name)
            except CopyRefused as exc:
                raise HTTPException(status_code=409, detail=str(exc)) from exc
            await conn.execute(
                "UPDATE platform.tenants SET dedicated_database_name = $1, updated_at = now() WHERE id = $2",
                db_name,
                body.tenant_id,
            )

    return {
        "status": "provisioned",
        "database": db_name,
        "applied_migrations": applied,
        "copied_rows": copied,
    }


@router.post("/tenants/migrate")
async def migrate_tenant(
    request: Request,
    body: MigrateTenantBody,
    _admin: PlatformAdminDep,
):
    """Copy a shop's rows between two prepared databases. It does not switch the shop."""
    pool = _migrate_pool(request)
    if pool is None:
        raise HTTPException(status_code=503, detail="Migrate database pool not configured")
    from services.migration_service import CopyRefused, admin_connection, copy_tenant_rows

    target_db = _database_name(body.target_db)
    source_db = _database_name(body.source_db) if body.source_db else None
    try:
        async with pool.acquire() as conn, conn.transaction():
            await _movable_tenant(conn, body.tenant_id, lock=True)
            if source_db is None:
                copied = await copy_tenant_rows(conn, body.tenant_id, target_db)
            else:
                async with admin_connection(source_db) as source, source.transaction():
                    copied = await copy_tenant_rows(source, body.tenant_id, target_db)
    except asyncpg.exceptions.InvalidCatalogNameError as exc:
        raise HTTPException(status_code=404, detail="Database not found") from exc
    except CopyRefused as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return {"status": "success", "copied_rows": copied}


def _migrate_pool(request: Request) -> asyncpg.Pool | None:
    return getattr(request.app.state, "migrate_pool", None)


def _tenant_row(row: Any, settings: Settings) -> dict[str, Any]:
    """A shop for the admin list, with the address its customers and staff open."""
    url = tenant_storefront_url(settings.storefront_public_base_url, row["subdomain"])
    out = {**dict(row), "storefront_url": url}
    if "closed_at" in out:
        closed = out["closed_at"]
        due = None if closed is None else closed.astimezone(SHOP_TZ).date() + timedelta(days=CLOSED_SHOP_DAYS)
        out["delete_due"] = due
        out["days_to_delete"] = None if due is None else (due - datetime.now(SHOP_TZ).date()).days
    return out


@router.get("/tenants")
async def list_tenants(
    request: Request,
    _admin: PlatformAdminDep,
    settings: SettingsDep,
):
    pool = _migrate_pool(request)
    if pool is None:
        raise HTTPException(status_code=503, detail="Migrate database pool not configured")
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """
            SELECT id, subdomain, display_name_en, display_name_bn, status,
                   dedicated_database_name, created_at, updated_at, closed_at
            FROM platform.tenants
            ORDER BY subdomain
            """
        )
    return {"items": [_tenant_row(r, settings) for r in rows]}


@router.patch("/tenants/{tenant_id}/status")
async def set_tenant_status(
    request: Request,
    tenant_id: UUID,
    body: TenantStatusBody,
    _admin: PlatformAdminDep,
    settings: SettingsDep,
):
    pool = _migrate_pool(request)
    if pool is None:
        raise HTTPException(status_code=503, detail="Migrate database pool not configured")
    async with pool.acquire() as conn, conn.transaction():
        old_status = await conn.fetchval(
            # NO KEY UPDATE, not UPDATE: audit inserts take KEY SHARE on this row
            # for their FK check while holding the audit lock; FOR UPDATE deadlocks.
            "SELECT status FROM platform.tenants WHERE id = $1 FOR NO KEY UPDATE",
            tenant_id,
        )
        if old_status is None:
            raise HTTPException(status_code=404, detail="Tenant not found")
        row = await conn.fetchrow(
            """
            UPDATE platform.tenants
            SET status = $2, updated_at = now(),
                -- A shop approved after registration starts its trial now.
                trial_ends_at = CASE WHEN status = 'pending' AND $2 = 'trialing'
                    THEN now() + make_interval(days => $3::int) ELSE trial_ends_at END,
                closed_at = CASE WHEN $2 IN ('canceled', 'deleted') THEN coalesce(closed_at, now()) END,
                last_payment_failed_at = CASE
                    WHEN $2 <> 'past_due' THEN last_payment_failed_at
                    WHEN status = 'past_due' THEN coalesce(last_payment_failed_at, now())
                    ELSE now()
                END
            WHERE id = $1
            RETURNING id, subdomain, display_name_en, display_name_bn, status,
                      dedicated_database_name, created_at, updated_at, closed_at
            """,
            tenant_id,
            body.status,
            settings.trial_days,
        )
        await conn.execute(
            """
            INSERT INTO tenant_data.audit_log
                (tenant_id, table_name, record_id, action, old_values, new_values, changed_by)
            VALUES ($1, 'platform.tenants', $1, 'UPDATE',
                    jsonb_build_object('status', $2::text),
                    jsonb_build_object('status', $3::text),
                    'platform-admin')
            """,
            tenant_id,
            old_status,
            body.status,
        )
        if old_status != body.status:
            # A later payment cancellation must not undo this decision.
            await conn.execute(
                "UPDATE platform.billing_transactions SET previous_status = NULL WHERE tenant_id = $1",
                tenant_id,
            )
    return _tenant_row(row, settings)

class DeleteTenantBody(BaseModel):
    confirm: str


# A live shop must be stopped first, so tills and users are already locked out.
DELETABLE_STATUSES = frozenset({"pending", "refused", "suspended", "deleted", "canceled"})


@router.delete("/tenants/{tenant_id}")
async def delete_tenant(
    request: Request,
    tenant_id: UUID,
    body: DeleteTenantBody,
    owner: PlatformOwnerDep,
):
    """Delete a shop and all of its data for good."""
    pool = _migrate_pool(request)
    if pool is None:
        raise HTTPException(status_code=503, detail="Migrate database pool not configured")
    from services.tenant_delete import delete_tenant_rows

    async with pool.acquire() as conn, conn.transaction():
        # The lock stops a status change from reactivating the shop mid-delete.
        tenant = await conn.fetchrow(
            "SELECT subdomain, status, dedicated_database_name FROM platform.tenants "
            "WHERE id = $1 FOR NO KEY UPDATE",
            tenant_id,
        )
        if tenant is None:
            raise HTTPException(status_code=404, detail="Tenant not found")
        if body.confirm.strip().lower() != tenant["subdomain"]:
            raise HTTPException(status_code=400, detail="Type the shop code to confirm")
        if tenant["status"] not in DELETABLE_STATUSES:
            raise HTTPException(status_code=409, detail="Suspend the shop before deleting it")
        if tenant.get("dedicated_database_name"):
            raise HTTPException(
                status_code=409, detail="Shop has its own database; remove it by hand"
            )
        await conn.execute("SET LOCAL lock_timeout = '10s'")
        await conn.execute(
            "INSERT INTO platform.tenant_deletions (tenant_id, subdomain, status, deleted_by) "
            "VALUES ($1, $2, $3, $4)",
            tenant_id,
            tenant["subdomain"],
            tenant["status"],
            owner,
        )
        await delete_tenant_rows(conn, tenant_id)
    logger.warning("%s deleted shop %s (%s)", owner, tenant["subdomain"], tenant_id)
    return {"status": "deleted", "subdomain": tenant["subdomain"]}


@router.get("/tenants/{tenant_id}/export")
async def export_tenant_data(
    request: Request,
    tenant_id: UUID,
    _admin: PlatformAdminDep,
):
    """
    Consolidates ALL data for a tenant into a single portable JSON structure.
    Used for secure offboarding or legal portability requests.
    """
    pool = _migrate_pool(request)
    if pool is None:
        raise HTTPException(status_code=503, detail="Migrate database pool not configured")

    async with pool.acquire() as conn:
        tenant = await conn.fetchrow("SELECT * FROM platform.tenants WHERE id = $1", tenant_id)
        if not tenant:
            raise HTTPException(status_code=404, detail="Tenant not found")
        
        from services.migration_service import admin_connection, export_tenant_rows

        own_db = tenant["dedicated_database_name"]
        if own_db:  # the rows left in the shared database are old
            async with admin_connection(own_db) as own:
                data = await export_tenant_rows(own, tenant_id)
        else:
            data = await export_tenant_rows(conn, tenant_id)

    return {"tenant_meta": dict(tenant), "data": data}


@router.post("/cron/dunning")
async def run_dunning_cron(
    request: Request,
    _admin: PlatformAdminDep,
    dry_run: bool = False,
):
    """
    SaaS Billing Platform Automation:
    1. Identifies tenants whose trial is over -> transitions to 'past_due' (Day 0)
    2. Identifies tenants in 'past_due' for > 14 days -> transitions to 'suspended' (Day 14)
    Suspended tenants automatically lose database access / API token validation.
    """
    pool = _migrate_pool(request)
    if pool is None:
        raise HTTPException(status_code=503, detail="Migrate database pool not configured")

    actions: dict[str, list[str]] = {"past_due": [], "suspended": []}

    async with pool.acquire() as conn:
        async with conn.transaction():
            # Rule 1: an ended trial, or an active shop past its paid date -> Past Due.
            # A shop without a date is never taken. FOR NO KEY UPDATE before the audit writes.
            ended = """
                SELECT t.id, t.subdomain, t.status
                FROM platform.tenants t
                WHERE ((t.status = 'trialing' AND t.trial_ends_at < now())
                    OR (t.status = 'active' AND EXISTS (
                            SELECT 1 FROM platform.subscriptions s
                             WHERE s.tenant_id = t.id AND s.status = 'active' AND s.expires_at < now())))
            """
            locked = await conn.fetch(ended + " ORDER BY t.id FOR NO KEY UPDATE OF t")
            # Read again under the locks: a payment may have been recorded while this run waited.
            past_due_targets = await conn.fetch(
                ended + " AND t.id = ANY($1::uuid[]) ORDER BY t.id", [r["id"] for r in locked]
            )
            for row in past_due_targets:
                if not dry_run:
                    await conn.execute(
                        """
                        UPDATE platform.tenants
                        SET status = 'past_due', updated_at = now(), last_payment_failed_at = now()
                        WHERE id = $1
                        """,
                        row["id"],
                    )
                    await conn.execute(
                        """
                        INSERT INTO tenant_data.audit_log
                            (tenant_id, table_name, record_id, action, old_values, new_values, changed_by)
                        VALUES ($1, 'platform.tenants', $1, 'UPDATE',
                                jsonb_build_object('status', $2::text),
                                jsonb_build_object('status', 'past_due'::text),
                                'dunning-cron')
                        """,
                        row["id"],
                        row["status"],
                    )
                actions["past_due"].append(row["subdomain"])

            # Rule 2: Past Due longer than 14 days -> Suspended (Locks down access)
            suspended_targets = await conn.fetch(
                """
                SELECT id, subdomain, status
                FROM platform.tenants
                WHERE status = 'past_due'
                  AND last_payment_failed_at < now() - interval '14 days'
                ORDER BY id
                FOR NO KEY UPDATE
                """
            )
            for row in suspended_targets:
                if not dry_run:
                    await conn.execute(
                        """
                        UPDATE platform.tenants
                        SET status = 'suspended', updated_at = now()
                        WHERE id = $1
                        """,
                        row["id"],
                    )
                    await conn.execute(
                        """
                        INSERT INTO tenant_data.audit_log
                            (tenant_id, table_name, record_id, action, old_values, new_values, changed_by)
                        VALUES ($1, 'platform.tenants', $1, 'UPDATE',
                                jsonb_build_object('status', $2::text),
                                jsonb_build_object('status', 'suspended'::text),
                                'dunning-cron')
                        """,
                        row["id"],
                        row["status"],
                    )
                actions["suspended"].append(row["subdomain"])

    return {"status": "success", "dry_run": dry_run, "processed_actions": actions}

