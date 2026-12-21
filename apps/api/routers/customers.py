from __future__ import annotations

from uuid import UUID

import asyncpg
from fastapi import APIRouter, HTTPException

from schemas import CustomerCreate, CustomerOut, CustomerUpdate, CustomerCollectionCreate, CustomerCollectionOut
from core.tenant_context import TenantCtxDep
from core.dependencies import StaffDep

router = APIRouter(prefix="/v1/tenant/customers", tags=["customers"])


@router.get("", response_model=list[CustomerOut])
async def list_customers(ctx: TenantCtxDep, _auth: StaffDep):
    from core.config import get_settings
    settings = get_settings()

    if ctx.dedicated_db is None and settings.testing:
        from utils.seed_loader import customers as seed_customers
        return [
            CustomerOut(
                id=UUID(c["id"]),
                tenant_id=UUID(c["tenant_id"]),
                code=c["code"],
                name_en=c["name_en"],
                name_bn=c["name_bn"],
                phone=c["phone"],
                email=c["email"],
                billing_address_en=c["billing_address_en"],
                billing_address_bn=c["billing_address_bn"],
                created_at=c["created_at"],
            )
            for c in seed_customers(ctx.subdomain or "demo")
        ]

    async with ctx.transaction() as conn:
        rows = await conn.fetch(
            """
            SELECT id, tenant_id, code, name_en, name_bn, phone, email,
                   billing_address_en, billing_address_bn, created_at
            FROM tenant_data.customers
            ORDER BY code
            """
        )
    return [_row_to_out(r) for r in rows]


@router.post("", response_model=CustomerOut, status_code=201)
async def create_customer(ctx: TenantCtxDep, body: CustomerCreate, _auth: StaffDep):
    name_en = body.name_en.strip()
    name_bn = (body.name_bn or "").strip() or name_en
    async with ctx.transaction() as conn:
        try:
            row = await conn.fetchrow(
                """
                INSERT INTO tenant_data.customers (
                    tenant_id, code, name_en, name_bn, phone, email,
                    billing_address_en, billing_address_bn
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                RETURNING id, tenant_id, code, name_en, name_bn, phone, email,
                          billing_address_en, billing_address_bn, created_at
                """,
                ctx.tenant_id,
                body.code.strip(),
                name_en,
                name_bn,
                body.phone,
                body.email,
                body.billing_address_en,
                body.billing_address_bn,
            )
        except asyncpg.exceptions.UniqueViolationError:
            raise HTTPException(status_code=409, detail="Customer code already exists")
    return _row_to_out(row)


@router.patch("/{customer_id}", response_model=CustomerOut)
async def update_customer(ctx: TenantCtxDep, customer_id: UUID, body: CustomerUpdate, _auth: StaffDep):
    async with ctx.transaction() as conn:
        existing = await conn.fetchrow(
            "SELECT id FROM tenant_data.customers WHERE id = $1 FOR UPDATE",
            customer_id,
        )
        if not existing:
            raise HTTPException(status_code=404, detail="Customer not found")

        row = await conn.fetchrow(
            """
            UPDATE tenant_data.customers
            SET name_en = COALESCE($2, name_en),
                name_bn = COALESCE($3, name_bn),
                phone = COALESCE($4, phone),
                email = COALESCE($5, email),
                billing_address_en = COALESCE($6, billing_address_en),
                billing_address_bn = COALESCE($7, billing_address_bn),
                updated_at = now()
            WHERE id = $1
            RETURNING id, tenant_id, code, name_en, name_bn, phone, email,
                      billing_address_en, billing_address_bn, created_at
            """,
            customer_id,
            body.name_en.strip() if body.name_en is not None else None,
            body.name_bn.strip() if body.name_bn is not None else None,
            body.phone,
            body.email,
            body.billing_address_en,
            body.billing_address_bn,
        )
    return _row_to_out(row)


@router.post("/collections", response_model=CustomerCollectionOut, status_code=201)
async def create_collection(ctx: TenantCtxDep, body: CustomerCollectionCreate, auth: StaffDep):
    """
    Records a payment from a customer to pay down their credit balance.
    """
    async with ctx.transaction() as conn:
        exists = await conn.fetchval(
            "SELECT id FROM tenant_data.customers WHERE id = $1",
            body.customer_id,
        )
        if not exists:
            raise HTTPException(status_code=404, detail="Customer not found")

        row = await conn.fetchrow(
            """
            INSERT INTO tenant_data.customer_collections (
                tenant_id, customer_id, amount, payment_method, reference_no, notes, collected_by
            ) VALUES ($1, $2, $3, $4, $5, $6, $7)
            RETURNING id, customer_id, amount, payment_method, reference_no, notes, created_at
            """,
            ctx.tenant_id, body.customer_id, body.amount, body.payment_method,
            body.reference_no, body.notes, auth["uid"]
        )

        # Debit Cash (1000) or Bank (1001) to balance the AR credit posted by trg_customer_collection_ledger
        asset_account = "1000" if body.payment_method == "cash" else "1001"
        await conn.execute(
            """
            INSERT INTO tenant_data.ledger_entries (
                tenant_id, account_code, debit, description, reference_type, reference_id
            ) VALUES ($1, $2, $3, $4, 'collection', $5)
            """,
            ctx.tenant_id,
            asset_account,
            body.amount,
            f"Collection ({body.payment_method})",
            row["id"],
        )
    return CustomerCollectionOut(**dict(row))


@router.get("/collections", response_model=list[CustomerCollectionOut])
async def list_collections(ctx: TenantCtxDep, _auth: StaffDep, customer_id: UUID | None = None):
    """
    Lists customer collections history.
    """
    query = (
        "SELECT id, customer_id, amount, payment_method, reference_no, notes, created_at "
        "FROM tenant_data.customer_collections WHERE tenant_id = $1"
    )
    args: list[object] = [ctx.tenant_id]

    if customer_id:
        query += " AND customer_id = $2"
        args.append(customer_id)

    query += " ORDER BY collection_date DESC, created_at DESC"

    async with ctx.transaction() as conn:
        rows = await conn.fetch(query, *args)
    return [CustomerCollectionOut(**dict(r)) for r in rows]


def _row_to_out(row: asyncpg.Record) -> CustomerOut:
    return CustomerOut(**dict(row))