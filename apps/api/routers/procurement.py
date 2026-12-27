from __future__ import annotations
from decimal import Decimal
from uuid import UUID
import asyncpg
from fastapi import APIRouter, HTTPException, Query
from core.dependencies import AccountantDep, AdminDep, BranchDep, ManagerDep
from schemas import (
    POCreate, POOut, POLineOut, 
    SupplierPaymentCreate, SupplierPaymentOut,
    DebitNoteOut, POEdit, SupplierPaymentEdit
)
from core.tenant_context import TenantCtxDep
from services import voids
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

            goods, decimals, total_amount = await _goods(conn, ctx, body.lines)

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

            line_rows = await _add_lines(conn, po_row["id"], goods, decimals)
    except asyncpg.exceptions.UniqueViolationError:
        raise HTTPException(status_code=409, detail="Purchase order number already exists")
    except asyncpg.exceptions.ForeignKeyViolationError:
        raise HTTPException(status_code=404, detail="Referenced supplier or product not found")

    return _po_row_to_out(po_row, line_rows)

async def _goods(conn, ctx, lines):
    """What the lines order, checked: (line, pieces, cost per piece, pack factor), and their total."""
    units = {
        row["id"]: row["unit"]
        for row in await conn.fetch(
            "SELECT id, unit FROM tenant_data.products WHERE id = ANY($1::uuid[])",
            [line.product_id for line in lines],
        )
    }
    goods = []
    for line in lines:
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
    total_amount = sum(line.amount(decimals) for line in lines)
    return goods, decimals, total_amount


async def _add_lines(conn, po_id: UUID, goods, decimals):
    rows = []
    for line, qty, unit_cost, factor in goods:
        rows.append(await conn.fetchrow(
            """
            INSERT INTO tenant_data.po_lines (
                po_id, product_id, qty, unit_cost, line_total, pack_id, pack_qty, pack_factor
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
            RETURNING *
            """,
            po_id, line.product_id, qty, unit_cost, line.amount(decimals), line.pack_id, line.pack_qty, factor,
        ))
    return rows


async def _lock_draft(conn, po_id: UUID):
    po = await conn.fetchrow("SELECT * FROM tenant_data.purchase_orders WHERE id = $1 FOR UPDATE", po_id)
    if not po:
        raise HTTPException(status_code=404, detail="PO not found")
    if po["is_opening"]:
        raise HTTPException(status_code=409, detail="An opening due is changed on its supplier")
    return po


async def _has_payment(conn, po_id: UUID) -> bool:
    return await conn.fetchval(
        "SELECT EXISTS (SELECT 1 FROM tenant_data.supplier_payments WHERE po_id = $1 AND voided_at IS NULL)", po_id
    )


@router.patch("/po/{po_id}", response_model=POOut)
async def edit_purchase_order(ctx: TenantCtxDep, po_id: UUID, body: POEdit, _auth: AccountantDep):
    """Change a draft order's lines, supplier or number."""
    try:
        async with ctx.transaction() as conn:
            po = await _lock_draft(conn, po_id)
            if po["status"] != "draft":
                raise HTTPException(status_code=409, detail="Only a draft order can be changed")
            supplier_id = body.supplier_id or po["supplier_id"]
            if supplier_id != po["supplier_id"]:
                if await _has_payment(conn, po_id):
                    raise HTTPException(status_code=409, detail="The order has a payment to its supplier")
                if not await conn.fetchval("SELECT id FROM tenant_data.suppliers WHERE id = $1", supplier_id):
                    raise HTTPException(status_code=404, detail="Supplier not found")

            goods, total = None, po["total_amount"]
            if body.lines:
                goods, decimals, total = await _goods(conn, ctx, body.lines)
                if total < po["amount_paid"]:
                    raise HTTPException(status_code=409, detail="The order would be less than what is paid on it")
                # The order takes the change log's lock: products first.
                await lock_products(conn, [line.product_id for line in body.lines])

            row = await conn.fetchrow(
                """
                UPDATE tenant_data.purchase_orders
                SET supplier_id = $2, po_no = $3, total_amount = $4, balance_due = $4 - amount_paid,
                    updated_at = now()
                WHERE id = $1
                RETURNING *
                """,
                po_id, supplier_id, (body.po_no or po["po_no"]).strip(), total,
            )
            if goods:
                await conn.execute("DELETE FROM tenant_data.po_lines WHERE po_id = $1", po_id)
                await _add_lines(conn, po_id, goods, decimals)
            lines = await conn.fetch("SELECT * FROM tenant_data.po_lines WHERE po_id = $1", po_id)
    except asyncpg.exceptions.UniqueViolationError:
        raise HTTPException(status_code=409, detail="Purchase order number already exists")
    except asyncpg.exceptions.ForeignKeyViolationError:
        raise HTTPException(status_code=404, detail="Referenced supplier or product not found")
    return _po_row_to_out(row, lines)


@router.post("/po/{po_id}/cancel", response_model=POOut)
async def cancel_purchase_order(ctx: TenantCtxDep, po_id: UUID, _auth: AccountantDep):
    """Cancel an order whose goods have not arrived and that nothing was paid on."""
    async with ctx.transaction() as conn:
        po = await _lock_draft(conn, po_id)
        if po["status"] != "canceled":
            if po["status"] not in ("draft", "sent"):
                raise HTTPException(status_code=409, detail="A received order is corrected with a return")
            if await _has_payment(conn, po_id):
                raise HTTPException(status_code=409, detail="Cancel the order's payment first")
            await conn.execute(
                "UPDATE tenant_data.purchase_orders SET status = 'canceled', updated_at = now() WHERE id = $1",
                po_id,
            )
        row = await conn.fetchrow("SELECT * FROM tenant_data.purchase_orders WHERE id = $1", po_id)
        lines = await conn.fetch("SELECT * FROM tenant_data.po_lines WHERE po_id = $1", po_id)
    return _po_row_to_out(row, lines)


@router.post("/po/{po_id}/receive", status_code=200)
async def receive_po(ctx: TenantCtxDep, po_id: UUID, auth: AccountantDep, branch: BranchDep):
    """
    Finalizes a PO and increases stock for all items.
    """
    async with ctx.transaction() as conn:
        po = await conn.fetchrow("SELECT status, po_no, total_amount FROM tenant_data.purchase_orders WHERE id = $1 FOR UPDATE", po_id)
        if not po: raise HTTPException(status_code=404, detail="PO not found")
        if po["status"] == "received": raise HTTPException(status_code=400, detail="PO already received")
        if po["status"] == "canceled": raise HTTPException(status_code=409, detail="This order was cancelled")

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
             - (SELECT COALESCE(SUM(amount), 0) FROM tenant_data.supplier_payments
                WHERE supplier_id = $1 AND voided_at IS NULL)
        """,
        supplier_id,
    )


async def _save_supplier_payment(ctx, body: SupplierPaymentCreate, auth, branch, entry_date=None, branch_id=None):
    async with ctx.transaction() as conn:
        po = body.po_id and await conn.fetchrow(
            "SELECT id, supplier_id, balance_due, status FROM tenant_data.purchase_orders WHERE id = $1 FOR UPDATE",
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
            if po["status"] == "canceled":
                raise HTTPException(status_code=409, detail="This order was cancelled")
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
            branch_id=branch_id or await branch.resolve(conn), created_by=auth["uid"], entry_date=entry_date,
        )
    return row

# A payment with who cancelled it.
_PAYMENTS = """
    SELECT p.*, (SELECT full_name FROM tenant_data.staff WHERE id = p.voided_by) AS voided_by_name
    FROM tenant_data.supplier_payments p
"""


def _payment_lock(payment_id: UUID):
    """The order and then the supplier are locked before the payment."""

    async def lock(conn):
        payment = await conn.fetchrow(
            "SELECT po_id, supplier_id FROM tenant_data.supplier_payments WHERE id = $1", payment_id
        )
        if not payment:
            return
        if payment["po_id"]:
            await conn.execute(
                "SELECT 1 FROM tenant_data.purchase_orders WHERE id = $1 FOR UPDATE", payment["po_id"]
            )
        await conn.execute(
            "SELECT 1 FROM tenant_data.suppliers WHERE id = $1 FOR NO KEY UPDATE", payment["supplier_id"]
        )

    return lock


async def _undo_payment(conn, payment) -> None:
    """The order's paid and due, from the payments that still stand. Returns already lowered its total."""
    if payment["po_id"]:
        await conn.execute(
            """
            UPDATE tenant_data.purchase_orders po
            SET amount_paid = s.paid, balance_due = GREATEST(po.total_amount - s.paid, 0), updated_at = now()
            FROM (SELECT COALESCE(SUM(amount), 0) AS paid FROM tenant_data.supplier_payments
                  WHERE po_id = $1 AND voided_at IS NULL) s
            WHERE po.id = $1
            """,
            payment["po_id"],
        )


@router.post("/payments/{payment_id}/void", response_model=SupplierPaymentOut)
async def void_supplier_payment(ctx: TenantCtxDep, payment_id: UUID, body: voids.VoidRequest, auth: ManagerDep):
    async with ctx.transaction() as conn:
        await voids.void(
            voids.Joined(ctx, conn), "supplier_payments", payment_id, auth, body,
            ref_type="supplier_payment", lock=_payment_lock(payment_id), undo=_undo_payment,
        )
        row = await conn.fetchrow(_PAYMENTS + " WHERE p.id = $1", payment_id)
    return SupplierPaymentOut(**dict(row))


@router.patch("/payments/{payment_id}", response_model=SupplierPaymentOut, status_code=201)
async def edit_supplier_payment(
    ctx: TenantCtxDep, payment_id: UUID, body: SupplierPaymentEdit, auth: AdminDep, branch: BranchDep
):
    """Correct a payment: the old one is cancelled and a new one recorded on the same date."""

    async def save(joined, conn, old):
        if await conn.fetchval("SELECT 1 FROM tenant_data.supplier_payments WHERE request_id = $1", body.request_id):
            raise request_id_used()
        values = voids.given(body, old, "amount", "payment_method", "payment_no", "ref_no")
        bank, money_branch = await voids.old_money(conn, "supplier_payment", old["id"], "credit")
        if body.bank_account_id or values["payment_method"] != old["payment_method"]:
            bank = body.bank_account_id
        new = await _save_supplier_payment(
            joined,
            SupplierPaymentCreate(
                supplier_id=old["supplier_id"], po_id=old["po_id"], payment_no=values["payment_no"],
                amount=values["amount"], payment_method=values["payment_method"], bank_account_id=bank,
                ref_no=values["ref_no"] or None, is_advance=old["is_advance"], request_id=body.request_id,
            ),
            auth, branch,
            entry_date=await voids.old_date(conn, "supplier_payment", old["id"]), branch_id=money_branch,
        )
        await conn.execute(
            "UPDATE tenant_data.supplier_payments SET created_at = $2 WHERE id = $1", new["id"], old["created_at"]
        )
        return new["id"]

    try:
        async with ctx.transaction() as conn:
            new = await voids.edit(
                voids.Joined(ctx, conn), "supplier_payments", payment_id, auth, body,
                ref_type="supplier_payment", save=save, lock=_payment_lock(payment_id), undo=_undo_payment,
            )
            row = await conn.fetchrow(_PAYMENTS + " WHERE p.id = $1", new["id"])
    except asyncpg.exceptions.UniqueViolationError:
        raise HTTPException(status_code=409, detail="Supplier payment number already exists")
    return SupplierPaymentOut(**dict(row))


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
        rows = await conn.fetch(_PAYMENTS + " ORDER BY p.created_at DESC")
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
