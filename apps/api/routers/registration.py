from __future__ import annotations
from typing import Annotated

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from passlib.context import CryptContext
import asyncpg
from starlette.concurrency import run_in_threadpool
from uuid import uuid4

from core.config import get_settings
from core.superuser import reject_reserved_username
from schemas import TermsVersion

router = APIRouter(prefix="/v1/register", tags=["onboarding"])
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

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
    reject_reserved_username(body.admin_username, get_settings())

    # Registration writes platform rows and the first staff row before any tenant
    # context exists, so it needs the BYPASSRLS migrate role.
    pool = getattr(request.app.state, "migrate_pool", None)
    if pool is None:
        raise HTTPException(status_code=503, detail="Registration unavailable")

    # Hashing takes about a quarter of a second: off the event loop, and before a connection is taken.
    pwd_hash = await run_in_threadpool(pwd_context.hash, body.admin_password)

    async with pool.acquire() as conn:
        async with conn.transaction():
            # 1. Create Tenant
            try:
                tenant_id = await conn.fetchval(
                    """
                    INSERT INTO platform.tenants (subdomain, display_name_en, display_name_bn, status, trial_ends_at)
                    VALUES ($1, $2, $3, 'trialing', now() + make_interval(days => $4::int))
                    RETURNING id
                    """,
                    body.subdomain.lower(), body.company_name_en, body.company_name_bn,
                    get_settings().trial_days,  # NULL: the trial has no end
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

    return {"status": "created", "subdomain": body.subdomain, "tenant_id": str(tenant_id)}
