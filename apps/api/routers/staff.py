from __future__ import annotations
from datetime import datetime, timezone
from uuid import UUID
import asyncpg
from fastapi import APIRouter, HTTPException
from passlib.context import CryptContext
from starlette.concurrency import run_in_threadpool
from core.config import get_settings
from core.superuser import reject_reserved_username
from core.tenant_context import TenantCtxDep
from core.dependencies import BranchChoice, ManagerDep, StaffDep
from schemas import StaffCreate, StaffUpdate

router = APIRouter(prefix="/v1/tenant/staff", tags=["management"])
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

@router.get("")
async def list_staff(ctx: TenantCtxDep, _auth: ManagerDep):
    from core.config import get_settings
    settings = get_settings()

    if ctx.dedicated_db is None and settings.testing:
        from utils.seed_loader import staff as seed_staff
        return {"items": seed_staff(ctx.subdomain or "demo")}

    async with ctx.transaction() as conn:
        rows = await conn.fetch("SELECT id, username, full_name, role, is_active, branch_id FROM tenant_data.staff")
    return {"items": [dict(r) for r in rows]}

@router.post("", status_code=201)
async def create_staff(ctx: TenantCtxDep, body: StaffCreate, auth: StaffDep):
    if auth["role"] != "admin":
        raise HTTPException(status_code=403, detail="Only admins can create staff")
    reject_reserved_username(body.username, get_settings())

    pwd_hash = await run_in_threadpool(pwd_context.hash, body.password)
    branch_id = body.branch_id
    try:
        async with ctx.transaction() as conn:
            # No branch_id means the main branch. A given one must be an active branch.
            if branch_id is not None:
                branch_id = await BranchChoice(branch_id).resolve(conn)
            row = await conn.fetchrow(
                """
                INSERT INTO tenant_data.staff (tenant_id, username, password_hash, full_name, role, branch_id)
                VALUES ($1, $2, $3, $4, $5, $6)
                RETURNING id, username, role, branch_id
                """,
                ctx.tenant_id, body.username, pwd_hash, body.full_name or body.username, body.role, branch_id,
            )
    except asyncpg.UniqueViolationError:
        raise HTTPException(status_code=409, detail="Username already exists")
    return dict(row)


@router.patch("/{staff_id}")
async def update_staff(ctx: TenantCtxDep, staff_id: UUID, body: StaffUpdate, auth: StaffDep):
    if auth["role"] != "admin":
        raise HTTPException(status_code=403, detail="Only admins can update staff")

    update_branch = "branch_id" in body.model_fields_set
    pwd_hash = await run_in_threadpool(pwd_context.hash, body.password) if body.password else None
    async with ctx.transaction() as conn:
        # Lock the active admins first, so two of them cannot remove each other at once.
        # The platform owner's row does not count: the shop needs an admin of its own.
        admins = await conn.fetch(
            """
            SELECT id FROM tenant_data.staff
            WHERE role = 'admin' AND is_active AND username <> $1
            ORDER BY id
            FOR NO KEY UPDATE
            """,
            get_settings().superuser_username.strip().lower(),
        )
        existing = await conn.fetchrow(
            "SELECT id, branch_id FROM tenant_data.staff WHERE id = $1 FOR NO KEY UPDATE",
            staff_id,
        )
        if not existing:
            raise HTTPException(status_code=404, detail="Staff member not found")
        stops_being_admin = body.is_active is False or body.role not in (None, "admin")
        if stops_being_admin and [a["id"] for a in admins] == [staff_id]:
            raise HTTPException(status_code=409, detail="The shop needs at least one active admin")
        # Taken after the lock: see the FOR SHARE in routers.auth.login.
        ends_sessions = pwd_hash is not None or body.is_active is False
        valid_from = datetime.now(timezone.utc) if ends_sessions else None

        next_branch = existing["branch_id"]
        if update_branch:
            if body.branch_id is not None:
                next_branch = await BranchChoice(body.branch_id).resolve(conn)
            else:
                next_branch = None

        row = await conn.fetchrow(
            """
            UPDATE tenant_data.staff
            SET full_name = COALESCE($2, full_name),
                role = COALESCE($3, role),
                is_active = COALESCE($4, is_active),
                branch_id = $5,
                password_hash = COALESCE($6, password_hash),
                sessions_valid_from = COALESCE($7, sessions_valid_from),
                updated_at = now()
            WHERE id = $1
            RETURNING id, username, full_name, role, is_active, branch_id
            """,
            staff_id,
            body.full_name,
            body.role,
            body.is_active,
            next_branch,
            pwd_hash,
            valid_from,
        )
    return dict(row)
