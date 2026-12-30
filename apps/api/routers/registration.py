from __future__ import annotations
from datetime import timedelta
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from passlib.context import CryptContext
import asyncpg
from starlette.concurrency import run_in_threadpool

from core.config import Settings, get_settings
from core.dependencies import SettingsDep
from core.host_tenant import subdomain_from_host
from core.superuser import reject_reserved_username
from schemas import TermsVersion
from services.login_limit import client_address
from services.password_rules import refuse_weak_password

router = APIRouter(prefix="/v1/register", tags=["onboarding"])
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Names that look like the platform itself.
RESERVED_NAMES = frozenset({"www", "api", "admin", "app", "mail", "static", "shop", "support", "shopper"})
_DAY = timedelta(days=1)


def _reserved_names(settings: Settings) -> set[str]:
    brand = "".join(c for c in settings.operator_brand.lower() if c.isascii() and c.isalnum())
    root = (settings.platform_root_domain or "").strip().lower().split(".")[0]
    return RESERVED_NAMES | ({brand, root} - {""})


async def _count_try(pool: asyncpg.Pool, address: str, settings: Settings) -> int:
    """Refuse (429) an address that tries too often; else note the try as a new shop."""
    async with pool.acquire() as conn, conn.transaction():
        await conn.execute("SELECT pg_advisory_xact_lock(hashtextextended($1, 0))", f"register:{address}")
        now = await conn.fetchval("SELECT clock_timestamp()")
        await conn.execute(
            "DELETE FROM platform.registration_tries WHERE id IN (SELECT id FROM platform.registration_tries "
            "WHERE at < $1 LIMIT 500 FOR UPDATE SKIP LOCKED)",
            now - _DAY,
        )
        row = await conn.fetchrow(
            "SELECT max(at) AS last, min(at) FILTER (WHERE created) AS first, "
            "count(*) FILTER (WHERE created) AS made "
            "FROM platform.registration_tries WHERE address = $1 AND at >= $2",
            address,
            now - _DAY,
        )
        wait = timedelta(0)
        if row["made"] >= settings.registration_daily_limit:
            wait = row["first"] + _DAY - now
        elif row["last"] is not None:
            wait = row["last"] + timedelta(seconds=settings.registration_min_seconds) - now
        if wait > timedelta(0):
            raise HTTPException(
                status_code=429,
                detail="Too many new shops from this address. Try again later.",
                headers={"Retry-After": str(int(wait.total_seconds()) + 1)},
            )
        return await conn.fetchval(
            "INSERT INTO platform.registration_tries (address, at) VALUES ($1, $2) RETURNING id", address, now
        )


@router.get("/certificate-allowed")
async def certificate_allowed(request: Request, settings: SettingsDep, domain: str = Query(max_length=253)):
    """Asked by the gateway before it gets a certificate: is this the name of a shop?"""
    name = subdomain_from_host(domain, platform_root_domain=settings.platform_root_domain)
    pool = getattr(request.app.state, "db_pool", None)
    if pool is None:
        raise HTTPException(status_code=503, detail="Database unavailable")
    if name is None:
        return {"allowed": False}
    async with pool.acquire() as conn:
        found = await conn.fetchval(
            "SELECT 1 FROM platform.tenants WHERE subdomain = $1 AND status NOT IN ('refused', 'deleted')", name
        )
    return {"allowed": found is not None}

class RegisterTenantBody(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    # The same rule as tenants_subdomain_format in the database.
    subdomain: str = Field(..., pattern="^[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?$")
    company_name_en: str = Field(..., min_length=1, max_length=200)
    company_name_bn: str = Field(..., min_length=1, max_length=200)
    admin_username: str = Field(..., min_length=3, max_length=50)
    # Kept exactly as typed: sign-in does not strip it either.
    admin_password: Annotated[str, StringConstraints(strip_whitespace=False, min_length=8, max_length=128)]
    # The version of the terms the person ticked. Without it there is no shop.
    terms_version: TermsVersion

@router.post("", status_code=201)
async def register_tenant(request: Request, body: RegisterTenantBody):
    """
    Self-service registration for new tenants.
    Creates the tenant record and the initial admin user.
    """
    settings = get_settings()
    reject_reserved_username(body.admin_username, settings)
    refuse_weak_password(body.admin_password, body.admin_username, body.subdomain)
    if body.subdomain.lower() in _reserved_names(settings):
        raise HTTPException(status_code=400, detail="This name is reserved")

    # Registration writes platform rows and the first staff row before any tenant
    # context exists, so it needs the BYPASSRLS migrate role.
    pool = getattr(request.app.state, "migrate_pool", None)
    if pool is None:
        raise HTTPException(status_code=503, detail="Registration unavailable")

    attempt = await _count_try(pool, client_address(request), settings)
    status = "pending" if settings.registration_approval else "trialing"

    # Hashing takes about a quarter of a second: off the event loop, and before a connection is taken.
    pwd_hash = await run_in_threadpool(pwd_context.hash, body.admin_password)

    try:
        async with pool.acquire() as conn:
            async with conn.transaction():
                # 1. Create Tenant
                try:
                    tenant_id = await conn.fetchval(
                        """
                        INSERT INTO platform.tenants (subdomain, display_name_en, display_name_bn, status, trial_ends_at)
                        VALUES ($1, $2, $3, $4,
                            CASE WHEN $4 = 'trialing' THEN now() + make_interval(days => $5::int) END)
                        RETURNING id
                        """,
                        body.subdomain.lower(), body.company_name_en, body.company_name_bn, status,
                        settings.trial_days,  # NULL: the trial has no end
                    )
                except asyncpg.exceptions.UniqueViolationError:
                    raise HTTPException(status_code=400, detail="Subdomain already taken")

                # The change log takes rows of this shop only.
                await conn.execute("SELECT set_config('app.tenant_id', $1, true)", str(tenant_id))

                # 2. Create Tenant Settings
                await conn.execute(
                    """
                    INSERT INTO platform.tenant_settings (
                        tenant_id, legal_title_en, legal_title_bn, terms_version, terms_accepted_at
                    )
                    VALUES ($1, $2, $3, $4, now())
                    """,
                    tenant_id, body.company_name_en, body.company_name_bn, body.terms_version
                )

                # Stock requests with no branch header use the main branch.
                await conn.execute(
                    """
                    INSERT INTO tenant_data.branches (tenant_id, name, code, is_main)
                    VALUES ($1, 'Main branch', 'MAIN', true)
                    """,
                    tenant_id
                )

                # 3. Create Admin Staff in the same schema (or dedicated if enabled)
                # Default to shared schema 'tenant_data' with GUC protection
                # Note: We need to set the tenant context to bypass RLS during setup or use shopper_migrate role.
                # For simplicity in this self-service, we insert into tenant_data.staff.
            
                await conn.execute(
                    """
                    INSERT INTO tenant_data.staff (tenant_id, username, password_hash, full_name, role, is_active)
                    VALUES ($1, $2, $3, $4, 'admin', true)
                    """,
                    tenant_id, body.admin_username, pwd_hash, body.company_name_en
                )

                # 4. Provision System Accounts (Chart of Accounts)
                await conn.execute("SELECT tenant_data.provision_system_accounts($1)", tenant_id)
    except BaseException:
        # No shop came of it: the try still spaces the next one, but is not one of the day's shops.
        async with pool.acquire() as conn:
            await conn.execute("UPDATE platform.registration_tries SET created = false WHERE id = $1", attempt)
        raise

    return {"status": "pending" if status == "pending" else "created", "subdomain": body.subdomain, "tenant_id": str(tenant_id)}
