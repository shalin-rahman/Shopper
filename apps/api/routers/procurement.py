from __future__ import annotations
from decimal import Decimal
from uuid import UUID
import asyncpg
from fastapi import APIRouter, HTTPException, Query
from core.dependencies import AccountantDep, BranchDep
from schemas import (
    POCreate, POOut, POLineOut, 
    SupplierPaymentCreate, SupplierPaymentOut,
    DebitNoteOut
)
from core.tenant_context import TenantCtxDep
from services.ledger import PAYABLE, money_account_for, post_pair, post_receipt
from services.packs import find_pack, piece_price, require_active
from services.payment_settlement import once_per_request, request_id_used
from services.stock import lock_products, record_movement
from services.units import require_qty, shop_rounding

router = APIRouter(prefix="/v1/tenant/procurement", tags=["procurement"])

@router.post("/po", response_model=POOut, status_code=201)
async def create_purchase_order(ctx: TenantCtxDep, body: POCreate, _auth: AccountantDep):
    try:
        async with ctx.transaction() as conn:
            supplier_exists = await conn.fetchval(
                "SELECT id FROM tenant_data.suppliers WHERE id = $1",
                body.supplier_id,
            )
            if not supplier_exists:
                raise HTTPException(status_code=404, detail="Supplier not found")

            units = {
                row["id"]: row["unit"]
                for row in await conn.fetch(
                    "SELECT id, unit FROM tenant_data.products WHERE id = ANY($1::uuid[])",
                    [line.product_id for line in body.lines],
                )
            }
            goods = []
            for line in body.lines:
                qty, unit_cost, factor = line.qty, line.unit_cost, None
                if line.pack_id and line.product_id in units:
                    pack = await find_pack(conn, line.product_id, line.pack_id)
                    require_active(pack)
                    factor = pack["factor"]
                    qty, unit_cost = line.pack_qty * factor, piece_price(line.pack_cost, factor)
                # An unknown product gets its 404 from the foreign key below.
                if line.product_id in units:
                    require_qty(units[line.product_id], qty)
                elif line.pack_id:
                    raise HTTPException(status_code=404, detail="Referenced supplier or product not found")
                goods.append((line, qty, unit_cost, factor))

            decimals = (await shop_rounding(conn, ctx.tenant_id)).purchase_line
            total_amount = sum(line.amount(decimals) for line in body.lines)

            # The order takes the change log's lock: products first.
            await lock_products(conn, [line.product_id for line in body.lines])

            # Create PO
            po_row = await conn.fetchrow(
                """
                INSERT INTO tenant_data.purchase_orders (
                    tenant_id, supplier_id, po_no, total_amount, balance_due, status
                ) VALUES ($1, $2, $3, $4, $4, 'draft')
                RETURNING *
                """,
                ctx.tenant_id, body.supplier_id, body.po_no.strip(), total_amount
            )

            po_id = po_row["id"]
            line_rows = []
            for line, qty, unit_cost, factor in goods:
                lr = await conn.fetchrow(
                    """
                    INSERT INTO tenant_data.po_lines (
                        po_id, product_id, qty, unit_cost, line_total, pack_id, pack_qty, pack_factor
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                    RETURNING *
                    """,
                    po_id, line.product_id, qty, unit_cost, line.amount(decimals), line.pack_id, line.pack_qty, factor
                )
                line_rows.append(lr)
    except asyncpg.exceptions.UniqueViolationError:
        raise HTTPException(status_code=409, detail="Purchase order number already exists")
    except asyncpg.exceptions.ForeignKeyViolationError:
        raise HTTPException(status_code=404, detail="Referenced supplier or product not found")

    return _po_row_to_out(po_row, line_rows)

@router.post("/po/{po_id}/receive", status_code=200)
async def receive_po(ctx: TenantCtxDep, po_id: UUID, auth: AccountantDep, branch: BranchDep):
    """
    Finalizes a PO and increases stock for all items.
    """
    async with ctx.transaction() as conn:
        po = await conn.fetchrow("SELECT status, po_no, total_amount FROM tenant_data.purchase_orders WHERE id = $1 FOR UPDATE", po_id)
        if not po: raise HTTPException(status_code=404, detail="PO not found")
        if po["status"] == "received": raise HTTPException(status_code=400, detail="PO already received")

        lines = await conn.fetch("SELECT * FROM tenant_data.po_lines WHERE po_id = $1 ORDER BY product_id", po_id)
        
        branch_id = await branch.resolve(conn)
        # All at once, before the first audited write (see pos_offline_punch).
        await lock_products(conn, [line["product_id"] for line in lines])
        for line in lines:
            await conn.execute(
                "UPDATE tenant_data.products SET buy_price = $1, updated_at = now() WHERE id = $2",
                line["unit_cost"], line["product_id"]
            )
            await record_movement(
                conn, ctx, branch_id, line["product_id"], "in", line["qty"], "po", po_id,
                f"Received PO: {po_id}", unit_cost=line["unit_cost"],
            )

        await conn.execute("UPDATE tenant_data.purchase_orders SET status = 'received', updated_at = now() WHERE id = $1", po_id)
        # What the shop owes is the order's own total.
        await post_receipt(
            conn, ctx, ref_type="purchase", ref_id=po_id, against=PAYABLE, paid=po["total_amount"],
            value=sum(line["qty"] * line["unit_cost"] for line in lines), text=f"Goods received, order {po['po_no']}",
            branch_id=branch_id, created_by=auth["uid"],
        )

    return {"status": "success", "message": "Inventory updated"}

@router.post("/payments", response_model=SupplierPaymentOut, status_code=201)
async def record_supplier_payment(ctx: TenantCtxDep, body: SupplierPaymentCreate, auth: AccountantDep, branch: BranchDep):
    try:
        row = await once_per_request(body.request_id, lambda: _save_supplier_payment(ctx, body, auth, branch))
    except asyncpg.exceptions.UniqueViolationError:
        raise HTTPException(status_code=409, detail="Supplier payment number already exists")
    except asyncpg.exceptions.ForeignKeyViolationError:
        raise HTTPException(status_code=404, detail="Referenced supplier or purchase order not found")

    return SupplierPaymentOut(**dict(row))


async def _earlier_supplier_payment(conn, body: SupplierPaymentCreate):
    """The payment this request already made, if any. The caller holds the order's lock, if there is an order."""
    if body.request_id is None:
        return None
    row = await conn.fetchrow(
        "SELECT * FROM tenant_data.supplier_payments WHERE request_id = $1", body.request_id
    )
    # The number and the reference name the payment on paper, so they count too.
    if row and (
        (row["supplier_id"], row["po_id"], row["amount"], row["payment_method"], row["payment_no"], row["ref_no"],
         row["is_advance"])
        != (body.supplier_id, body.po_id, body.amount, body.payment_method, body.payment_no.strip(), body.ref_no,
            body.is_advance)
    ):
        raise request_id_used()
    return row


async def _owed_to_supplier(conn, supplier_id: UUID) -> Decimal:
    """Received orders less every payment. Below zero, the supplier owes the shop."""
    return await conn.fetchval(
        """
        SELECT (SELECT COALESCE(SUM(total_amount), 0) FROM tenant_data.purchase_orders
                WHERE supplier_id = $1 AND status = 'received')
             - (SELECT COALESCE(SUM(amount), 0) FROM tenant_data.supplier_payments WHERE supplier_id = $1)
        """,
        supplier_id,
    )


async def _save_supplier_payment(ctx, body: SupplierPaymentCreate, auth, branch):
    async with ctx.transaction() as conn:
        po = body.po_id and await conn.fetchrow(
            "SELECT id, supplier_id, balance_due FROM tenant_data.purchase_orders WHERE id = $1 FOR UPDATE",
            body.po_id,
        )
        # Before the checks below: a repeat of a full payment finds the order with nothing due.
        earlier = await _earlier_supplier_payment(conn, body)
        if earlier:
            return earlier

        # The lock keeps two payments from both using the same amount owed.
        supplier_exists = await conn.fetchval(
            "SELECT id FROM tenant_data.suppliers WHERE id = $1 FOR NO KEY UPDATE",
            body.supplier_id,
        )
        if not supplier_exists:
            raise HTTPException(status_code=404, detail="Supplier not found")

        if body.po_id:
            if not po:
                raise HTTPException(status_code=404, detail="Purchase order not found")
            if po["supplier_id"] != body.supplier_id:
                raise HTTPException(status_code=400, detail="Purchase order belongs to a different supplier")
            if body.amount > Decimal(str(po["balance_due"])):
                raise HTTPException(status_code=409, detail="Payment exceeds purchase order balance due")
        elif not body.is_advance and body.amount > await _owed_to_supplier(conn, body.supplier_id):
            raise HTTPException(status_code=409, detail="Payment exceeds what the shop owes this supplier")

        row = await conn.fetchrow(
            """
            INSERT INTO tenant_data.supplier_payments (
                tenant_id, supplier_id, po_id, payment_no, amount, payment_method, ref_no, request_id, is_advance
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
            RETURNING *
            """,
            ctx.tenant_id, body.supplier_id, body.po_id, body.payment_no.strip(),
            body.amount, body.payment_method, body.ref_no, body.request_id, body.is_advance,
        )

        if body.po_id:
            await conn.execute(
                """
                UPDATE tenant_data.purchase_orders 
                SET amount_paid = amount_paid + $1, 
                    balance_due = balance_due - $1,
                    updated_at = now()
                WHERE id = $2
                """,
                body.amount, body.po_id
            )
        await post_pair(
            conn, ctx, ref_type="supplier_payment", ref_id=row["id"], debit=PAYABLE,
            credit=await money_account_for(conn, ctx, body.payment_method, body.bank_account_id), amount=body.amount,
            text=f"Supplier payment {body.payment_no.strip()} ({body.payment_method})",
            branch_id=await branch.resolve(conn), created_by=auth["uid"],
        )
    return row

@router.get("/po", response_model=list[POOut])
async def list_purchase_orders(
    ctx: TenantCtxDep, _auth: AccountantDep,
    with_opening: bool = Query(False, description="Also the opening dues, which can be paid but were never ordered"),
):
    async with ctx.transaction() as conn:
        rows = await conn.fetch(
            "SELECT * FROM tenant_data.purchase_orders WHERE $1 OR NOT is_opening ORDER BY created_at DESC",
            with_opening,
        )
        results = []
        for r in rows:
            lines = await conn.fetch("SELECT * FROM tenant_data.po_lines WHERE po_id = $1", r["id"])
            results.append(_po_row_to_out(r, lines))
        return results

@router.get("/payments", response_model=list[SupplierPaymentOut])
async def list_supplier_payments(ctx: TenantCtxDep, _auth: AccountantDep):
    async with ctx.transaction() as conn:
        rows = await conn.fetch("SELECT * FROM tenant_data.supplier_payments ORDER BY created_at DESC")
        return [SupplierPaymentOut(**dict(r)) for r in rows]

@router.get("/returns", response_model=list[DebitNoteOut])
async def list_purchase_returns(ctx: TenantCtxDep, _auth: AccountantDep):
    async with ctx.transaction() as conn:
        rows = await conn.fetch("SELECT * FROM tenant_data.debit_notes ORDER BY created_at DESC")
        return [
            DebitNoteOut(
                id=r["id"],
                note_no=r["note_no"],
                reference_id=r["reference_id"] or r["po_id"],
                reason=r["reason"],
                total_adjustment=r["total_adjustment"],
                created_at=r["created_at"]
            ) for r in rows
        ]

def _po_row_to_out(row: asyncpg.Record, lines: list[asyncpg.Record]) -> POOut:
    d = dict(row)
    for k in ("total_amount", "amount_paid", "balance_due"):
        if d.get(k) is not None: d[k] = Decimal(str(d[k]))
    
    out_lines = []
    for lr in lines:
        ld = dict(lr)
        ld["qty"] = Decimal(str(ld["qty"]))
        ld["unit_cost"] = Decimal(str(ld["unit_cost"]))
        ld["line_total"] = Decimal(str(ld["line_total"]))
        out_lines.append(POLineOut(**ld))
    
    d["lines"] = out_lines
    return POOut(**d)
