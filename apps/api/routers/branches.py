from __future__ import annotations
from datetime import datetime
from uuid import UUID

import asyncpg
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, field_validator

from core.tenant_context import TenantCtxDep
from core.dependencies import AdminDep, StaffDep

router = APIRouter(prefix="/v1/tenant/branches", tags=["branches"])


class _Details(BaseModel):
    """What a branch prints on its papers, and who runs it. All optional."""

    address_en: str | None = Field(default=None, max_length=500)
    address_bn: str | None = Field(default=None, max_length=500)
    phone: str | None = Field(default=None, max_length=64)
    manager_id: UUID | None = None

    @field_validator("address_en", "address_bn", "phone")
    @classmethod
    def trimmed(cls, value: str | None) -> str | None:
        return value.strip() or None if value else None


class BranchCreate(_Details):
    name: str = Field(..., max_length=120)
    code: str = Field(..., max_length=20)

    @field_validator("name", "code")
    @classmethod
    def not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("must not be blank")
        return value


class BranchUpdate(_Details):
    """A detail left out is kept; one sent empty is cleared."""

    name: str | None = Field(default=None, max_length=120)
    is_active: bool | None = None

    @field_validator("name")
    @classmethod
    def not_blank(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("must not be blank")
        return value.strip() if value else value


class BranchOut(BaseModel):
    id: UUID
    name: str
    code: str
    is_main: bool
    is_active: bool
    created_at: datetime
    address_en: str | None = None
    address_bn: str | None = None
    phone: str | None = None
    manager_id: UUID | None = None


async def _check_manager(conn, manager_id: UUID | None) -> None:
    if manager_id and not await conn.fetchval(
        "SELECT EXISTS (SELECT 1 FROM tenant_data.staff WHERE id = $1 AND is_active)", manager_id
    ):
        raise HTTPException(status_code=400, detail="The manager must be an active staff member")


@router.get("", response_model=list[BranchOut])
async def list_branches(ctx: TenantCtxDep, _auth: StaffDep):
    async with ctx.transaction() as conn:
        rows = await conn.fetch(
            "SELECT * FROM tenant_data.branches ORDER BY is_main DESC, name"
        )
    return [BranchOut(**dict(r)) for r in rows]


@router.post("", response_model=BranchOut, status_code=201)
async def create_branch(ctx: TenantCtxDep, body: BranchCreate, _auth: AdminDep):
    async with ctx.transaction() as conn:
        await _check_manager(conn, body.manager_id)
        try:
            row = await conn.fetchrow(
                """
                INSERT INTO tenant_data.branches (tenant_id, name, code, address_en, address_bn, phone, manager_id)
                VALUES ($1, $2, $3, $4, $5, $6, $7)
                RETURNING *
                """,
                ctx.tenant_id,
                body.name,
                body.code.upper(),
                body.address_en,
                body.address_bn,
                body.phone,
                body.manager_id,
            )
        except asyncpg.exceptions.UniqueViolationError:
            raise HTTPException(status_code=409, detail="A branch with this code already exists")
    return BranchOut(**dict(row))


@router.patch("/{branch_id}", response_model=BranchOut)
async def update_branch(ctx: TenantCtxDep, branch_id: UUID, body: BranchUpdate, _auth: AdminDep):
    async with ctx.transaction() as conn:
        current = await conn.fetchrow(
            "SELECT * FROM tenant_data.branches WHERE id = $1 FOR NO KEY UPDATE",
            branch_id,
        )
        if not current:
            raise HTTPException(status_code=404, detail="Branch not found")
        # Requests with no X-Shopper-Branch header use the main branch, so it must stay active.
        if current["is_main"] and body.is_active is False:
            raise HTTPException(status_code=400, detail="The main branch cannot be deactivated")
        # Transfers refuse inactive branches, so stock left here could never be moved out.
        if body.is_active is False and await conn.fetchval(
            "SELECT EXISTS (SELECT 1 FROM tenant_data.stock_levels WHERE branch_id = $1 AND quantity <> 0)",
            branch_id,
        ):
            raise HTTPException(status_code=409, detail="Move this branch's stock out before deactivating it")

        # A manager who was disabled since stays until someone picks another.
        if body.manager_id != current["manager_id"]:
            await _check_manager(conn, body.manager_id)

        details = {
            field: getattr(body, field) if field in body.model_fields_set else current[field]
            for field in _Details.model_fields
        }
        row = await conn.fetchrow(
            """
            UPDATE tenant_data.branches
            SET name = COALESCE($2, name), is_active = COALESCE($3, is_active),
                address_en = $4, address_bn = $5, phone = $6, manager_id = $7, updated_at = now()
            WHERE id = $1
            RETURNING *
            """,
            branch_id,
            body.name,
            body.is_active,
            details["address_en"],
            details["address_bn"],
            details["phone"],
            details["manager_id"],
        )
    return BranchOut(**dict(row))
