from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any, AsyncIterator
from uuid import UUID

import asyncpg
from fastapi import HTTPException, Request


def subdomain_from_request(request: Request) -> str | None:
    from core.config import get_settings

    settings = getattr(request.app.state, "settings", None) or get_settings()
    # The header lets any caller pick a tenant, so it only works in dev setups.
    if settings.allow_tenant_override:
        raw = (request.headers.get("X-Shopper-Tenant") or "").strip().lower()
        if raw:
            return raw
    return getattr(request.state, "tenant_subdomain", None)


# Tenants in these states may sign in and transact. Trial and past-due tenants
# keep access; suspended, canceled, deleted and pending ones do not.
TRANSACTING_TENANT_STATUSES: tuple[str, ...] = ("active", "trialing", "past_due")
# The web sign-in page shows its own text for this one.
PENDING_SHOP_DETAIL = "This shop is waiting for approval"


async def resolve_tenant_id(pool: asyncpg.Pool, subdomain: str) -> dict[str, Any]:
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            "SELECT id, dedicated_database_name FROM platform.tenants "
            "WHERE subdomain = $1 AND status = ANY($2::text[])",
            subdomain,
            list(TRANSACTING_TENANT_STATUSES),
        )
    if not row:
        async with pool.acquire() as conn:
            waiting = await conn.fetchrow(
                "SELECT 1 FROM platform.tenants WHERE subdomain = $1 AND status = 'pending'", subdomain
            )
        if waiting:
            raise HTTPException(status_code=403, detail=PENDING_SHOP_DETAIL)
        raise HTTPException(status_code=404, detail="Unknown or inactive tenant")
    return dict(row)


@asynccontextmanager
async def tenant_transaction(
    request: Request, tenant_id: UUID, dedicated_db: str | None = None
) -> AsyncIterator[asyncpg.Connection]:
    from core.db import get_tenant_pool
    pool = await get_tenant_pool(request, dedicated_db)
    
    async with pool.acquire() as conn:
        async with conn.transaction():
            # Choose isolation strategy based on configuration
            from core.config import get_settings
            settings = get_settings()
            if settings.tenant_isolation_mode == "schema":
                # Assume a schema named after the tenant UUID exists
                schema_name = f"tenant_{tenant_id}"
                await conn.execute(f'SET search_path = "{schema_name}"')
            else:
                # Default RLS approach
                await conn.execute(
                    "SELECT set_config('app.tenant_id', $1, true)",
                    str(tenant_id),
                )
            # The audit trigger reads this. Local to the transaction, so the next request on
            # this connection does not inherit it; without a staff member it logs "system".
            staff_id = getattr(request.state, "staff_id", None)
            if staff_id:
                await conn.execute("SELECT set_config('app.changed_by', $1, true)", staff_id)
            # Dates taken in SQL (::date, CURRENT_DATE) are the shop's dates, not the server's.
            await conn.execute("SET LOCAL TIME ZONE 'Asia/Dhaka'")
            yield conn

from dataclasses import dataclass
from typing import Annotated
from fastapi import Depends

from core.dependencies import SettingsDep

@dataclass
class TenantCtx:
    tenant_id: UUID
    subdomain: str
    dedicated_db: str | None
    request: Request

    @asynccontextmanager
    async def transaction(self) -> AsyncIterator[asyncpg.Connection]:
        async with tenant_transaction(self.request, self.tenant_id, self.dedicated_db) as conn:
            yield conn

async def resolve_tenant_ctx(request: Request, settings: SettingsDep) -> TenantCtx:
    cached = getattr(request.state, "tenant_context", None)
    if cached is not None:
        return cached

    sub = subdomain_from_request(request)
    if not sub:
        raise HTTPException(status_code=400, detail="Tenant subdomain required")
    pool = getattr(request.app.state, "db_pool", None)
    if pool is None:
        if settings.testing:
            context = TenantCtx(
                tenant_id=UUID(int=0),
                subdomain=sub,
                dedicated_db=None,
                request=request,
            )
            request.state.tenant_context = context
            return context
        raise HTTPException(status_code=503, detail="Database unavailable")
    tenant = await resolve_tenant_id(pool, sub)
    context = TenantCtx(
        tenant_id=tenant["id"],
        subdomain=sub,
        dedicated_db=tenant.get("dedicated_database_name"),
        request=request,
    )
    request.state.tenant_context = context
    return context

TenantCtxDep = Annotated[TenantCtx, Depends(resolve_tenant_ctx)]
