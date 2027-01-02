"""Orders from the public page: placed by anyone, answered by the shop's staff (D52)."""
from __future__ import annotations

import json
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query

from core.dependencies import BranchDep, StaffDep
from core.tenant_context import TenantCtxDep
from routers.invoices import _create_invoice, issue_draft
from schemas import InvoiceCreate, InvoiceIssue, InvoiceLineCreate
from schemas.storefront import OrderOut, OrderProgressUpdate, StorefrontOrderCreate, StorefrontOrderPlacedOut
from services.stock import lock_products
from services.storefront_orders import place_order
from services.voids import Joined

public_router = APIRouter(prefix="/v1/storefront/orders", tags=["storefront"])
router = APIRouter(prefix="/v1/tenant/orders", tags=["orders"])

_SELECT = """
    SELECT o.*, i.invoice_no, i.status AS invoice_status, i.balance_due
    FROM tenant_data.storefront_orders o
    LEFT JOIN tenant_data.invoices i ON i.id = o.invoice_id
"""


def _out(row) -> OrderOut:
    data = dict(row)
    data["lines"] = json.loads(data["lines"])
    data["ref"] = str(data["id"])[:8]
    return OrderOut(**data)


@public_router.post("", response_model=StorefrontOrderPlacedOut, status_code=201)
async def create_order(ctx: TenantCtxDep, body: StorefrontOrderCreate):
    """Ask the shop for goods. No account; nothing is sold or reserved until the shop accepts."""
    async with ctx.transaction() as conn:
        order_id, total = await place_order(conn, ctx.tenant_id, body)
    return StorefrontOrderPlacedOut(id=order_id, ref=str(order_id)[:8], total=total)


@router.get("", response_model=list[OrderOut])
async def list_orders(
    ctx: TenantCtxDep,
    _auth: StaffDep,
    status: Literal["new", "accepted", "rejected"] | None = None,
    limit: int = Query(default=100, ge=1, le=200),
):
    async with ctx.transaction() as conn:
        rows = await conn.fetch(
            f"{_SELECT} WHERE ($1::text IS NULL OR o.status = $1) ORDER BY o.created_at DESC LIMIT $2",
            status,
            limit,
        )
    return [_out(r) for r in rows]


async def _lock(conn, order_id: UUID):
    row = await conn.fetchrow("SELECT * FROM tenant_data.storefront_orders WHERE id = $1 FOR UPDATE", order_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Order not found")
    return row


async def _read(conn, order_id: UUID) -> OrderOut:
    return _out(await conn.fetchrow(f"{_SELECT} WHERE o.id = $1", order_id))


@router.post("/{order_id}/accept", response_model=OrderOut)
async def accept_order(ctx: TenantCtxDep, order_id: UUID, auth: StaffDep, branch: BranchDep):
    """Make the sale: an issued, unpaid invoice. If stock is short nothing changes."""
    async with ctx.transaction() as conn:
        order = await _lock(conn, order_id)
        if order["status"] == "accepted":
            return await _read(conn, order_id)
        if order["status"] != "new":
            raise HTTPException(status_code=409, detail="This order was rejected")
        lines = [InvoiceLineCreate(**line) for line in json.loads(order["lines"])]
        # Before the invoice's first audited insert, as for any sale.
        await lock_products(conn, [line.product_id for line in lines if line.product_id])
        body = InvoiceCreate(
            lines=lines,
            notes=f"Web order: {order['customer_name']}, {order['phone']}",
            delivery_address=order["address"],
        )
        invoice = await _create_invoice(
            Joined(ctx, conn), body, auth, branch, prices_include_vat=order["prices_include_vat"]
        )
        await issue_draft(conn, ctx, invoice.id, InvoiceIssue(), auth, branch, numbers_later=True)
        await conn.execute(
            """
            UPDATE tenant_data.storefront_orders
            SET status = 'accepted', progress = 'preparing', invoice_id = $2, decided_by = $3, decided_at = now()
            WHERE id = $1
            """,
            order_id,
            invoice.id,
            UUID(str(auth["uid"])),
        )
        return await _read(conn, order_id)


@router.post("/{order_id}/reject", response_model=OrderOut)
async def reject_order(ctx: TenantCtxDep, order_id: UUID, auth: StaffDep):
    async with ctx.transaction() as conn:
        order = await _lock(conn, order_id)
        if order["status"] == "accepted":
            raise HTTPException(status_code=409, detail="This order was accepted. Cancel its invoice instead")
        if order["status"] == "new":
            await conn.execute(
                """
                UPDATE tenant_data.storefront_orders
                SET status = 'rejected', decided_by = $2, decided_at = now() WHERE id = $1
                """,
                order_id,
                UUID(str(auth["uid"])),
            )
        return await _read(conn, order_id)


@router.post("/{order_id}/progress", response_model=OrderOut)
async def set_progress(ctx: TenantCtxDep, order_id: UUID, body: OrderProgressUpdate, _auth: StaffDep):
    async with ctx.transaction() as conn:
        order = await _lock(conn, order_id)
        if order["status"] != "accepted":
            raise HTTPException(status_code=409, detail="Accept the order first")
        if body.progress == "on_the_way" and order["fulfilment"] != "delivery":
            raise HTTPException(status_code=409, detail="A pickup order is not sent out")
        await conn.execute(
            "UPDATE tenant_data.storefront_orders SET progress = $2 WHERE id = $1", order_id, body.progress
        )
        return await _read(conn, order_id)
