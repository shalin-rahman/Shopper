from __future__ import annotations
from datetime import date, timedelta
from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID, uuid4
import io
import asyncpg
from fastapi import APIRouter, HTTPException, Query, Response
from pydantic import BaseModel, Field, model_validator
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import inch

from core.modules import require_module
from core.clock import SHOP_TZ, shop_today
from core.tenant_context import TenantCtxDep
from core.dependencies import AccountantDep, AdminDep, BranchChoice, BranchDep, ManagerDep, limited_staff_uid
from services import serials, voids
from services.ledger import EQUITY, INVENTORY, PAYABLE, STOCK_LOSS, money_account_for, post_receipt, post_stock
from services.packs import check_line, find_pack, piece_price, require_active
from services.payment_settlement import request_id_used
from services.purchase_receipts import ReceivedLine, save_receipt
from services.stock import (
    change_stock, earlier_movement, lock_levels, lock_products, record_movement, request_id_conflicts, same_qty,
)
from services.units import QTY_LIMIT, format_qty, line_money, require_qty, shop_rounding

router = APIRouter(prefix="/v1/tenant/inventory", tags=["inventory"], dependencies=[require_module("inventory")])


# The pieces' serial numbers, for a product marked as having them.
SerialList = Annotated[list[str] | None, Field(max_length=1000)]


class StockReceiveRequest(BaseModel):
    """In base units (`qty`, `unit_cost`), or in packs of the product (`pack_id`, `pack_qty`, `pack_cost`)."""
    sku: str = Field(..., min_length=1)
    qty: Decimal | None = Field(default=None, gt=0)
    type: Literal["in", "receive", "return_in", "gift_in"] = "receive"
    unit_cost: Decimal | None = Field(default=None, ge=0, max_digits=18, decimal_places=4)
    pack_id: UUID | None = None
    pack_qty: Decimal | None = Field(default=None, gt=0, lt=QTY_LIMIT)
    pack_cost: Decimal | None = Field(default=None, ge=0, max_digits=18, decimal_places=4)
    # How goods without a purchase order were paid (D14). Gifts and returns have no payment.
    paid_by: Literal["cash", "bank", "wallet", "supplier_credit", "owner"] = "owner"
    bank_account_id: UUID | None = None
    supplier_id: UUID | None = None
    notes: str | None = None
    reason_code: str | None = None
    batch_no: str | None = Field(default=None, max_length=64)
    expiry_date: date | None = None
    serials: SerialList = None
    # The same id on a retry, so the change counts once.
    request_id: UUID | None = None

    @model_validator(mode="after")
    def _payment(self):
        check_line(self, ("qty",), ("pack_qty",))
        if (self.unit_cost if self.pack_id else self.pack_cost) is not None:
            raise ValueError("Give pack_cost with a pack, and unit_cost without one")
        if self.paid_by != "owner":
            if self.is_free:
                raise ValueError("Gifts and returns are not paid for")
            if not (self.unit_cost or self.pack_cost):
                raise ValueError("Goods that were paid for need a unit cost")
        if self.paid_by == "supplier_credit" and self.supplier_id is None:
            raise ValueError("Choose the supplier who gave the credit")
        return self

    def paid(self, decimals: int = 2) -> Decimal:
        """Rounded like a purchase order."""
        if self.pack_id:
            return line_money(self.pack_qty, self.pack_cost, decimals)
        return line_money(self.qty, self.unit_cost, decimals)

    @property
    def is_free(self) -> bool:
        return self.type in ("gift_in", "return_in")


class BatchUpdate(BaseModel):
    batch_no: str | None = Field(default=None, max_length=64)
    expiry_date: date | None = None


class StockAdjustRequest(BaseModel):
    sku: str = Field(..., min_length=1)
    qty: Decimal = Field(..., gt=0)
    type: Literal["out", "damage", "return_out", "gift_out", "expired"] = "damage"
    notes: str | None = None
    reason_code: str | None = None
    serials: SerialList = None
    # The same id on a retry, so the change counts once.
    request_id: UUID | None = None


class StockTransferRequest(BaseModel):
    # Send exactly one of these.
    product_id: UUID | None = None
    sku: str | None = None
    qty: Decimal = Field(..., gt=0)
    to_branch_id: UUID
    # None means the main branch.
    from_branch_id: UUID | None = None
    notes: str | None = None
    serials: SerialList = None
    # The same id on a retry, so the change counts once.
    request_id: UUID | None = None

    @model_validator(mode="after")
    def _one_product_key(self):
        if self.sku is not None:
            self.sku = self.sku.strip() or None
        if (self.product_id is None) == (self.sku is None):
            raise ValueError("Send exactly one of product_id or sku")
        return self


def _active_or_repeat(arg: int) -> str:
    """A repeat is still answered when the product was switched off after the first request."""
    return (
        "(is_active OR EXISTS (SELECT 1 FROM tenant_data.stock_transactions t"
        f" WHERE t.request_id = ${arg}::uuid))"
    )


async def _same_delivery(conn, earlier, body: StockReceiveRequest, unit_cost: Decimal | None) -> bool:
    """Whether a repeated request names the same cost and payment as the first one."""
    # A repeat without a cost is not compared: the first one took the average of that moment.
    same_cost = unit_cost is None or (
        earlier["unit_cost"] is not None and same_qty(earlier["unit_cost"], unit_cost)
    )
    if not same_cost or (earlier["paid_by"] or "owner") != body.paid_by:
        return False
    return body.paid_by != "supplier_credit" or body.supplier_id == await conn.fetchval(
        "SELECT supplier_id FROM tenant_data.purchase_orders WHERE id = $1", earlier["reference_id"]
    )


async def _credit_order(
    conn, ctx, body: StockReceiveRequest, product_id: UUID, qty, unit_cost, factor, paid, branch_id, created_by,
):
    """A received order for goods taken on credit, so that they are paid and returned like any other."""
    if not await conn.fetchval("SELECT id FROM tenant_data.suppliers WHERE id = $1", body.supplier_id):
        raise HTTPException(status_code=404, detail="Supplier not found")
    order_id = uuid4()
    order = await conn.fetchrow(
        """
        INSERT INTO tenant_data.purchase_orders (
            id, tenant_id, supplier_id, po_no, total_amount, balance_due, status
        ) VALUES ($1, $2, $3, $4, $5, $5, 'received')
        RETURNING id, po_no, total_amount
        """,
        order_id, ctx.tenant_id, body.supplier_id, f"DR-{shop_today():%y%m%d}-{order_id.hex[:6].upper()}",
        paid,
    )
    line_id = await conn.fetchval(
        """
        INSERT INTO tenant_data.po_lines (
            po_id, product_id, qty, unit_cost, line_total, pack_id, pack_qty, pack_factor
        ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8) RETURNING id
        """,
        order["id"], product_id, qty, unit_cost, order["total_amount"], body.pack_id, body.pack_qty, factor,
    )
    await save_receipt(
        conn, ctx, po_id=order["id"], branch_id=branch_id, invoice_date=shop_today(), created_by=created_by,
        lines=[ReceivedLine(line_id, product_id, qty, order["total_amount"], unit_cost, unit_cost=unit_cost)],
    )
    return order


def _default_cost(product) -> Decimal | None:
    """The cost of goods received without one: the average, else the buy price. None when both are missing."""
    return product["wac_cost"] or product["buy_price"] or None


def _serials_of(product, qty: Decimal, given: list[str] | None) -> list[str]:
    numbers = serials.clean(given)
    serials.require_marked(product["has_serials"], numbers)
    serials.require_at_most(qty, numbers)
    return numbers


@router.post("/receive", status_code=201)
async def stock_receive(ctx: TenantCtxDep, body: StockReceiveRequest, auth: ManagerDep, branch: BranchDep):
    """
    Increases stock. Reasons: purchase, gift_in, return_in.
    """
    async with request_id_conflicts(), ctx.transaction() as conn:
        # The one product row, locked before any stock row, as lock_products does.
        product = await conn.fetchrow(
            "SELECT id, unit, has_serials, wac_cost, buy_price FROM tenant_data.products"
            f" WHERE sku = $1 AND {_active_or_repeat(2)} FOR UPDATE",
            body.sku.strip(),
            body.request_id,
        )
        if not product:
            raise HTTPException(status_code=404, detail="Product SKU not found")
        branch_id = await branch.resolve(conn)
        reason = body.reason_code or body.type
        qty, unit_cost, pack, factor = body.qty, body.unit_cost, None, None
        if body.pack_id:
            pack = await find_pack(conn, product["id"], body.pack_id)
            factor = pack["factor"]
            qty = body.pack_qty * factor
            unit_cost = None if body.pack_cost is None else piece_price(body.pack_cost, factor)
        earlier = await earlier_movement(
            conn, body.request_id, branch_id, product["id"], "in", qty, reason
        )
        if earlier:
            if not await _same_delivery(conn, earlier, body, unit_cost):
                raise request_id_used()
            return {"id": earlier["id"], "type": body.type, "status": "recorded"}
        if pack:
            require_active(pack)
        require_qty(product["unit"], qty)
        numbers = _serials_of(product, qty, body.serials)
        if unit_cost is None:
            unit_cost = _default_cost(product)
            if unit_cost is None:
                raise HTTPException(
                    status_code=422,
                    detail="This product has no average cost or buy price yet: enter a unit cost (0 if it cost nothing)",
                )

        order, paid = None, None
        if not body.is_free and body.paid_by != "owner":
            paid = body.paid((await shop_rounding(conn, ctx.tenant_id)).purchase_line)
        if body.paid_by == "supplier_credit":
            order = await _credit_order(
                conn, ctx, body, product["id"], qty, unit_cost, factor, paid, branch_id, auth["uid"]
            )
        tx = await record_movement(
            conn, ctx, branch_id, product["id"], "in", qty,
            "po" if order else "manual", order and order["id"], body.notes,
            unit_cost=unit_cost, reason_code=reason, request_id=body.request_id,
            paid_by=None if body.is_free else body.paid_by,
            paid_amount=paid if body.paid_by == "cash" else None,
        )
        if body.batch_no or body.expiry_date:
            await conn.execute(
                "UPDATE tenant_data.cost_layers SET batch_no = $2, expiry_date = $3 WHERE transaction_id = $1",
                tx["id"], (body.batch_no or "").strip() or None, body.expiry_date,
            )
        await serials.add(conn, ctx, branch_id, product["id"], numbers, kind="received", tx_id=tx["id"])
        sku = body.sku.strip()
        if order:
            await post_receipt(
                conn, ctx, ref_type="purchase", ref_id=order["id"], against=PAYABLE, paid=order["total_amount"],
                value=qty * unit_cost, text=f"Goods on credit, order {order['po_no']}",
                branch_id=branch_id, created_by=auth["uid"],
            )
        elif body.is_free:
            await post_stock(conn, ctx, tx, STOCK_LOSS, f"{sku}: {reason}", created_by=auth["uid"])
        elif body.paid_by == "owner":
            await post_stock(conn, ctx, tx, EQUITY, f"{sku}: received (owner)", created_by=auth["uid"])
        else:
            await post_receipt(
                conn, ctx, ref_type="stock_in", ref_id=tx["id"], against=await money_account_for(conn, ctx, body.paid_by, body.bank_account_id),
                paid=paid, value=qty * unit_cost, text=f"{sku}: received ({body.paid_by})",
                branch_id=branch_id, created_by=auth["uid"],
            )
        return {"id": tx["id"], "type": body.type, "status": "recorded"}


_BATCH_SELECT = """
    SELECT c.id, p.sku, p.name_en, p.name_bn, c.batch_no, c.expiry_date, c.quantity_remaining,
           c.created_at
      FROM tenant_data.cost_layers c
      JOIN tenant_data.products p ON p.id = c.product_id
     WHERE c.quantity_remaining > 0
"""


@router.get("/batches")
async def list_batches(ctx: TenantCtxDep, _auth: AccountantDep, sku: str = Query(..., min_length=1)):
    """Deliveries of one product that still have stock, in the order they will be sold."""
    async with ctx.transaction() as conn:
        rows = await conn.fetch(
            _BATCH_SELECT + " AND p.sku = $1 ORDER BY c.expiry_date ASC NULLS LAST, c.created_at",
            sku.strip(),
        )
    return [dict(r) for r in rows]


@router.get("/expiring")
async def list_expiring(ctx: TenantCtxDep, _auth: AccountantDep, days: int = Query(90, ge=0, le=3650)):
    """Stock that has expired or expires within `days`, across all branches."""
    async with ctx.transaction() as conn:
        rows = await conn.fetch(
            _BATCH_SELECT + " AND c.expiry_date <= $1 ORDER BY c.expiry_date, p.sku",
            shop_today() + timedelta(days=days),
        )
    return [dict(r) for r in rows]


@router.patch("/batches/{batch_id}", status_code=204)
async def update_batch(ctx: TenantCtxDep, batch_id: UUID, body: BatchUpdate, _auth: ManagerDep):
    """Add or correct the batch and expiry of a delivery, however the stock came in."""
    async with ctx.transaction() as conn:
        result = await conn.execute(
            "UPDATE tenant_data.cost_layers SET batch_no = $2, expiry_date = $3 WHERE id = $1",
            batch_id, (body.batch_no or "").strip() or None, body.expiry_date,
        )
    if result == "UPDATE 0":
        raise HTTPException(status_code=404, detail="Delivery not found")

@router.post("/adjust", status_code=201)
async def stock_adjust(ctx: TenantCtxDep, body: StockAdjustRequest, auth: ManagerDep, branch: BranchDep):
    """
    Decreases stock. Reasons: damage, return_out, gift_out, expired.
    """
    async with request_id_conflicts(), ctx.transaction() as conn:
        # The one product row, locked before any stock row, as lock_products does.
        product = await conn.fetchrow(
            f"SELECT id, unit, has_serials FROM tenant_data.products WHERE sku = $1 AND {_active_or_repeat(2)} FOR UPDATE",
            body.sku.strip(),
            body.request_id,
        )
        if not product:
            raise HTTPException(status_code=404, detail="Product SKU not found")
        branch_id = await branch.resolve(conn)
        reason = body.reason_code or body.type
        earlier = await earlier_movement(
            conn, body.request_id, branch_id, product["id"], "out", body.qty, reason
        )
        if earlier:
            return {"id": earlier["id"], "type": body.type, "status": "recorded"}
        require_qty(product["unit"], body.qty)
        numbers = _serials_of(product, body.qty, body.serials)
        await lock_levels(conn, branch_id, [product["id"]])
        gone = await serials.take(conn, branch_id, product["id"], numbers)

        # Raises 409 if the branch holds less than qty.
        tx = await record_movement(
            conn, ctx, branch_id, product["id"], "out", body.qty,
            "manual", None, body.notes, reason_code=reason, request_id=body.request_id, numbered=len(gone),
        )
        await serials.log(conn, ctx, gone, "written_off", tx_id=tx["id"])
        await post_stock(conn, ctx, tx, STOCK_LOSS, f"{body.sku.strip()}: {reason}", created_by=auth["uid"])
        return {"id": tx["id"], "type": body.type, "status": "recorded"}

@router.post("/transfer", status_code=201)
async def create_stock_transfer(ctx: TenantCtxDep, body: StockTransferRequest, auth: ManagerDep):
    """
    Moves stock from one branch to another and returns Mushak 6.5 info.
    The returned id is the transfer_out row, which the 6.5 PDF prints.
    """
    async with request_id_conflicts(), ctx.transaction() as conn:
        # The one product row, locked before any stock row, as lock_products does.
        product = await conn.fetchrow(
            f"""
            SELECT id, unit, has_serials FROM tenant_data.products
            WHERE ($1::uuid IS NULL OR id = $1) AND ($2::text IS NULL OR sku = $2) AND {_active_or_repeat(3)}
            FOR UPDATE
            """,
            body.product_id,
            body.sku,
            body.request_id,
        )
        if not product:
            raise HTTPException(status_code=404, detail="Product not found")

        # A role held to its own branch may only send from there.
        from_id = await BranchChoice(body.from_branch_id, limited_staff_uid(auth)).resolve(conn)
        to_id = await BranchChoice(body.to_branch_id).resolve(conn)
        if from_id == to_id:
            raise HTTPException(status_code=400, detail="Source and destination branch are the same")

        earlier = await earlier_movement(
            conn, body.request_id, from_id, product["id"], "transfer_out", body.qty, "branch_transfer"
        )
        if earlier:
            sent_to = await conn.fetchval(
                """
                SELECT branch_id FROM tenant_data.stock_transactions
                WHERE reference_type = 'transfer' AND reference_id = $1 AND transaction_type = 'transfer_in'
                """,
                earlier["id"],
            )
            if sent_to != to_id:
                raise request_id_used()
            return {"id": earlier["id"], "mushak_form": "6.5", "status": "recorded"}
        require_qty(product["unit"], body.qty)
        numbers = _serials_of(product, body.qty, body.serials)

        # Lock both branches' rows in branch order so two opposite transfers cannot deadlock.
        levels = {}
        for branch_id in sorted([from_id, to_id]):
            levels[branch_id] = await lock_levels(conn, branch_id, [product["id"]])
        if levels[from_id][product["id"]] < body.qty:
            raise HTTPException(status_code=409, detail="Insufficient stock at the source branch")

        notes = body.notes or "Branch transfer"
        moved = await serials.take(conn, from_id, product["id"], numbers, move_to=to_id)
        sent = await record_movement(
            conn, ctx, from_id, product["id"], "transfer_out", body.qty,
            "transfer", None, notes, reason_code="branch_transfer", request_id=body.request_id, numbered=len(moved),
        )
        arrived = await record_movement(
            conn, ctx, to_id, product["id"], "transfer_in", body.qty,
            "transfer", sent["id"], notes, reason_code="branch_transfer",
        )
        await serials.log(conn, ctx, moved, "moved_out", branch_id=from_id, tx_id=sent["id"])
        await serials.log(conn, ctx, moved, "moved_in", branch_id=to_id, tx_id=arrived["id"])
        return {"id": sent["id"], "mushak_form": "6.5", "status": "recorded"}

@router.get("/transfer/{tx_id}/mushak-6-5", responses={200: {"content": {"application/pdf": {}}}})
async def get_mushak_6_5_pdf(ctx: TenantCtxDep, tx_id: UUID, _auth: AccountantDep):
    async with ctx.transaction() as conn:
        tx = await conn.fetchrow(
            """
            SELECT tx.*, p.name_en, p.sku, p.unit,
                   fb.name AS from_branch, tb.name AS to_branch
            FROM tenant_data.stock_transactions tx
            JOIN tenant_data.products p ON tx.product_id = p.id
            LEFT JOIN tenant_data.branches fb ON fb.id = tx.branch_id
            LEFT JOIN tenant_data.stock_transactions rx
                ON rx.reference_type = 'transfer' AND rx.reference_id = tx.id
               AND rx.transaction_type = 'transfer_in'
            LEFT JOIN tenant_data.branches tb ON tb.id = rx.branch_id
            WHERE tx.id = $1
              AND tx.reference_type = 'transfer' AND tx.transaction_type IN ('transfer_out', 'out')
            """,
            tx_id
        )
        if not tx:
            raise HTTPException(status_code=404, detail="Transaction not found")
            
        settings = await conn.fetchrow("SELECT * FROM platform.tenant_settings WHERE tenant_id = $1", ctx.tenant_id)

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    width, height = A4
    
    # Mushak 6.5 Header
    c.setFont("Helvetica-Bold", 14)
    c.drawCentredString(width/2, height - 1*inch, "Government of the People's Republic of Bangladesh")
    c.setFont("Helvetica", 10)
    c.drawCentredString(width/2, height - 1.2*inch, "National Board of Revenue")
    c.setFont("Helvetica-Bold", 16)
    c.drawCentredString(width/2, height - 1.6*inch, "Mushak 6.5 - Challan for Transfer of Goods")

    c.setFont("Helvetica", 10)
    c.drawRightString(width - 1*inch, height - 2*inch, f"Date: {tx['created_at'].astimezone(SHOP_TZ).strftime('%Y-%m-%d')}")
    c.drawString(1*inch, height - 2*inch, f"BIN: {settings['bin'] if settings else 'N/A'}")
    c.drawString(1*inch, height - 2.2*inch, f"Registered Name: {settings['legal_title_en'] if settings else ctx.subdomain}")

    # Transfer Details
    c.rect(1*inch, height - 4*inch, width - 2*inch, 1.5*inch)
    c.drawString(1.2*inch, height - 2.8*inch, f"Product SKU: {tx['sku']}")
    c.drawString(1.2*inch, height - 3.0*inch, f"Description: {tx['name_en']}")
    c.drawString(1.2*inch, height - 3.2*inch, f"Quantity: {format_qty(abs(tx['quantity']))} {tx['unit']}")
    # Transfers made before per-branch stock have no transfer_in row; their notes name the places.
    movement = f"{tx['from_branch']} -> {tx['to_branch']}" if tx["to_branch"] else str(tx["notes"])
    c.drawString(1.2*inch, height - 3.4*inch, f"Movement: {movement[:70]}")

    c.drawString(1*inch, height - 4.5*inch, "Signature of Issuing Officer:")
    c.line(1*inch, height - 5*inch, 3*inch, height - 5*inch)
    
    c.showPage()
    c.save()
    
    return Response(content=buf.getvalue(), media_type="application/pdf")

_HISTORY = """
    SELECT tx.*, p.sku, p.name_en, p.name_bn, p.has_serials, v.full_name AS voided_by_name
    FROM tenant_data.stock_transactions tx
    JOIN tenant_data.products p ON tx.product_id = p.id
    LEFT JOIN tenant_data.staff v ON v.id = tx.voided_by
"""


@router.get("/history", status_code=200)
async def get_inventory_history(ctx: TenantCtxDep, _auth: AccountantDep):
    """
    Returns full history of stock transactions for auditing.
    """
    async with ctx.transaction() as conn:
        rows = await conn.fetch(
            f"{_HISTORY} WHERE {voids.current_only('stock_transactions', 'tx')} ORDER BY tx.created_at DESC LIMIT 100")
        return await voids.with_earlier(conn, rows, _HISTORY, "tx")


class StockChangeEdit(voids.VoidRequest):
    qty: Decimal | None = Field(default=None, gt=0, lt=QTY_LIMIT)
    # Only for goods that came in.
    unit_cost: Decimal | None = Field(default=None, ge=0, max_digits=18, decimal_places=4)
    notes: str | None = Field(default=None, max_length=500)
    # None keeps the numbers of the change being corrected.
    serials: SerialList = None


def _keeps_layers(old, body: StockChangeEdit) -> bool:
    """A write-off whose quantity stays: the same goods are gone, so no cost layer or batch changes."""
    return old["transaction_type"] == "out" and body.qty in (None, old["quantity"])


async def _undo_change(conn, ctx, old, keep_layers: bool) -> None:
    """Take back a movement made by hand, at the cost it was made at."""
    if old["reference_type"] != "manual" or old["transaction_type"] not in ("in", "out"):
        raise HTTPException(status_code=409, detail="Only a stock change made by hand can be edited")
    if old["transaction_type"] == "out":
        await change_stock(conn, ctx, old["branch_id"], old["product_id"], old["quantity"])
        await serials.undo_movement(conn, ctx, old["id"])
        if keep_layers:
            return
        if old["layers_taken"] is not None:
            # Migration 086: back into the layers it came from, with their batches and expiry dates.
            await conn.execute(
                "UPDATE tenant_data.cost_layers n SET quantity_remaining = n.quantity_remaining + t.qty"
                " FROM jsonb_to_recordset($1::jsonb) AS t(layer uuid, qty numeric) WHERE n.id = t.layer",
                old["layers_taken"],
            )
        else:
            await conn.execute(
                "INSERT INTO tenant_data.cost_layers"
                " (tenant_id, product_id, transaction_id, quantity_original, quantity_remaining, unit_cost)"
                " VALUES ($1, $2, $3, $4, $4, $5)",
                ctx.tenant_id, old["product_id"], old["id"], old["quantity"], old["unit_cost"] or 0,
            )
    else:
        untouched = await conn.fetchval(
            "UPDATE tenant_data.cost_layers SET quantity_remaining = 0"
            " WHERE transaction_id = $1 AND quantity_remaining = quantity_original RETURNING id",
            old["id"],
        )
        if untouched is None:
            raise HTTPException(status_code=409, detail="Some of these goods have already left stock")
        await change_stock(conn, ctx, old["branch_id"], old["product_id"], -old["quantity"])
        await serials.undo_movement(conn, ctx, old["id"])
        await serials.check_left(conn, old["branch_id"], old["product_id"])
    await conn.execute(
        """
        UPDATE tenant_data.products p SET wac_cost = s.value / s.stock
        FROM (SELECT SUM(quantity_remaining) AS stock, SUM(quantity_remaining * unit_cost) AS value
              FROM tenant_data.cost_layers WHERE product_id = $1 AND quantity_remaining > 0) s
        WHERE p.id = $1 AND s.stock > 0
        """,
        old["product_id"],
    )


async def _save_change(conn, ctx, old, body: StockChangeEdit, auth) -> UUID:
    """The corrected movement and its journal, dated like the old one."""
    values = voids.given(body, old, "notes")
    qty = old["quantity"] if body.qty is None else body.qty
    product = await conn.fetchrow("SELECT sku, unit, has_serials FROM tenant_data.products WHERE id = $1", old["product_id"])
    require_qty(product["unit"], qty)
    given = body.serials
    if given is None and product["has_serials"]:
        given = await serials.undone(conn, old["id"])
    numbers = _serials_of(product, qty, given)
    inward = old["transaction_type"] == "in"
    ref_type = "stock_in" if inward else "stock_out"
    day = await voids.old_date(conn, ref_type, old["id"])
    unit_cost, paid, account = None, None, None
    keep_layers = _keeps_layers(old, body)
    if inward:
        unit_cost = old["unit_cost"] if body.unit_cost is None else body.unit_cost
    elif keep_layers:
        unit_cost = old["unit_cost"]
    by = old["paid_by"] if inward else None
    if by not in (None, "owner"):
        if not unit_cost:
            raise HTTPException(status_code=422, detail="Goods that were paid for need a unit cost")
        # The account and the sum of the old journal. A rounding line (inventory, stock loss) is not money.
        line = await conn.fetchrow(
            "SELECT account_code, sum(credit) AS paid FROM tenant_data.ledger_entries"
            " WHERE reference_type = $1 AND reference_id = $2 AND credit > 0 AND account_code <> ALL($3::text[])"
            " GROUP BY account_code",
            ref_type, old["id"], [INVENTORY, STOCK_LOSS],
        )
        account = line and line["account_code"]
        before = old["paid_amount"] or (line and line["paid"])
        decimals = (await shop_rounding(conn, ctx.tenant_id)).purchase_line
        if before and same_qty(unit_cost, old["unit_cost"]):
            # Not qty x unit_cost: the piece cost of a pack is rounded, and what was paid is not.
            paid = before if qty == old["quantity"] else line_money(qty, before / old["quantity"], decimals)
        else:
            paid = line_money(qty, unit_cost, decimals)
    if keep_layers:
        # Migration 085: this movement takes nothing from the cost layers.
        await conn.execute("SELECT set_config('shopper.keep_layers', 'on', true)")
    gone = [] if inward else await serials.take(conn, old["branch_id"], old["product_id"], numbers)
    tx = await record_movement(
        conn, ctx, old["branch_id"], old["product_id"], old["transaction_type"], qty, "manual", None,
        values["notes"] or None, unit_cost=unit_cost, reason_code=old["reason_code"], paid_by=by,
        paid_amount=paid if by == "cash" else None, numbered=len(gone),
    )
    if inward:
        await serials.add(conn, ctx, old["branch_id"], old["product_id"], numbers, kind="received", tx_id=tx["id"])
    await serials.log(conn, ctx, gone, "written_off", tx_id=tx["id"])
    if keep_layers:
        await conn.execute("SELECT set_config('shopper.keep_layers', 'off', true)")
        await conn.execute(
            "UPDATE tenant_data.stock_transactions SET layers_taken = $2::jsonb WHERE id = $1",
            tx["id"], old["layers_taken"])
    await conn.execute("UPDATE tenant_data.stock_transactions SET created_at = $2 WHERE id = $1", tx["id"], old["created_at"])
    if inward:
        await conn.execute(
            "UPDATE tenant_data.cost_layers n SET batch_no = o.batch_no, expiry_date = o.expiry_date"
            " FROM tenant_data.cost_layers o WHERE n.transaction_id = $1 AND o.transaction_id = $2",
            tx["id"], old["id"],
        )
    sku, staff, reason = product["sku"], auth["uid"], old["reason_code"]
    if by not in (None, "owner"):
        await post_receipt(
            conn, ctx, ref_type=ref_type, ref_id=tx["id"],
            # The original account, even one switched off since.
            against=account or await money_account_for(conn, ctx, by, None), paid=paid, value=qty * unit_cost,
            text=f"{sku}: received ({by})", branch_id=old["branch_id"], created_by=staff, entry_date=day,
        )
    else:
        against = EQUITY if by == "owner" else STOCK_LOSS
        await post_stock(conn, ctx, tx, against, f"{sku}: {reason}", created_by=staff, entry_date=day)
    return tx["id"]


@router.patch("/changes/{tx_id}", status_code=201)
async def edit_stock_change(ctx: TenantCtxDep, tx_id: UUID, body: StockChangeEdit, auth: AdminDep):
    """Correct a change made by hand: the old one is undone and a new one recorded on the same date."""
    ref: dict = {}

    async def lock(conn):
        row = await conn.fetchrow(
            "SELECT product_id, transaction_type FROM tenant_data.stock_transactions WHERE id = $1", tx_id
        )
        if row:
            await lock_products(conn, [row["product_id"]])
            ref["type"] = "stock_in" if row["transaction_type"] == "in" else "stock_out"

    async def save(joined, conn, old):
        return await _save_change(conn, joined, old, body, auth)

    try:
        async with ctx.transaction() as conn:
            await lock(conn)
            new = await voids.edit(
                voids.Joined(ctx, conn), "stock_transactions", tx_id, auth, body,
                ref_type=ref.get("type", "stock_in"), save=save,
                undo=lambda c, old: _undo_change(c, ctx, old, _keeps_layers(old, body)),
            )
    except asyncpg.UniqueViolationError:
        raise request_id_used()
    return dict(new)


@router.get("/low-stock")
async def low_stock(ctx: TenantCtxDep, _auth: AccountantDep, branch: BranchDep):
    """Active products at or under their reorder level in the branch. Suggests filling to twice the level."""
    async with ctx.transaction() as conn:
        rows = await conn.fetch(
            """
            SELECT p.id AS product_id, p.sku, p.name_en, p.name_bn, p.unit,
                   COALESCE(s.quantity, 0) AS quantity, p.reorder_level,
                   GREATEST(2 * p.reorder_level - COALESCE(s.quantity, 0), 1) AS suggested_qty
              FROM tenant_data.products p
              LEFT JOIN tenant_data.stock_levels s ON s.product_id = p.id AND s.branch_id = $1
             WHERE p.is_active AND COALESCE(s.quantity, 0) <= p.reorder_level
             ORDER BY p.name_en, p.sku
            """,
            await branch.resolve(conn),
        )
    return [dict(r) for r in rows]


class CountCreate(BaseModel):
    note: str | None = Field(default=None, max_length=200)


class CountedLine(BaseModel):
    product_id: UUID
    # None takes the line back to "not counted".
    counted_qty: Decimal | None = Field(..., ge=0, lt=QTY_LIMIT, decimal_places=4)


class CountedLines(BaseModel):
    lines: list[CountedLine] = Field(..., min_length=1, max_length=500)


_COUNT_COLUMNS = "id, branch_id, status, note, created_at, closed_at"


async def _count_row(conn, branch: BranchChoice, count_id: UUID, *, lock: bool = False):
    row = await conn.fetchrow(
        f"SELECT {_COUNT_COLUMNS} FROM tenant_data.stock_counts WHERE id = $1" + (" FOR UPDATE" if lock else ""),
        count_id,
    )
    if row is None:
        raise HTTPException(status_code=404, detail="Stock count not found")
    await branch.check_access(conn, row["branch_id"])
    return row


def _require_open(count) -> None:
    if count["status"] != "open":
        raise HTTPException(status_code=409, detail=f"This stock count is already {count['status']}")


async def _count_detail(conn, count_id: UUID) -> dict:
    """moved_qty is what changed between the start and the counting; difference is what approval writes."""
    count = await conn.fetchrow(f"SELECT {_COUNT_COLUMNS} FROM tenant_data.stock_counts WHERE id = $1", count_id)
    lines = await conn.fetch(
        """
        SELECT l.product_id, p.sku, p.name_en, p.name_bn, p.unit, l.snapshot_qty, l.counted_qty,
               l.expected_qty - l.snapshot_qty AS moved_qty, l.counted_qty - l.expected_qty AS difference
          FROM tenant_data.stock_count_lines l
          JOIN tenant_data.products p ON p.id = l.product_id
         WHERE l.count_id = $1
         ORDER BY p.name_en, p.sku
        """,
        count_id,
    )
    return {**dict(count), "lines": [dict(line) for line in lines]}


@router.post("/counts", status_code=201)
async def start_count(ctx: TenantCtxDep, body: CountCreate, auth: AccountantDep, branch: BranchDep):
    """Start a count of the branch: one line per active product, with the stock of this moment."""
    async with ctx.transaction() as conn:
        branch_id = await branch.resolve(conn)
        count_id = await conn.fetchval(
            """
            INSERT INTO tenant_data.stock_counts (tenant_id, branch_id, note, created_by)
            VALUES ($1, $2, $3, $4)
            ON CONFLICT (tenant_id, branch_id) WHERE status = 'open' DO NOTHING
            RETURNING id
            """,
            ctx.tenant_id, branch_id, (body.note or "").strip() or None, UUID(str(auth["uid"])),
        )
        if count_id is None:
            raise HTTPException(status_code=409, detail="A stock count is already open in this branch")
        await conn.execute(
            """
            INSERT INTO tenant_data.stock_count_lines (tenant_id, count_id, product_id, snapshot_qty)
            SELECT $1, $2, p.id, COALESCE(s.quantity, 0)
              FROM tenant_data.products p
              LEFT JOIN tenant_data.stock_levels s ON s.product_id = p.id AND s.branch_id = $3
             WHERE p.is_active
            """,
            ctx.tenant_id, count_id, branch_id,
        )
        return await _count_detail(conn, count_id)


@router.get("/counts")
async def list_counts(ctx: TenantCtxDep, _auth: AccountantDep, branch: BranchDep):
    """The last 20 counts of the branch, newest first."""
    async with ctx.transaction() as conn:
        rows = await conn.fetch(
            f"SELECT {_COUNT_COLUMNS} FROM tenant_data.stock_counts"
            " WHERE branch_id = $1 ORDER BY created_at DESC LIMIT 20",
            await branch.resolve(conn),
        )
    return [dict(r) for r in rows]


@router.get("/counts/{count_id}")
async def get_count(ctx: TenantCtxDep, count_id: UUID, _auth: AccountantDep, branch: BranchDep):
    async with ctx.transaction() as conn:
        await _count_row(conn, branch, count_id)
        return await _count_detail(conn, count_id)


@router.put("/counts/{count_id}/lines")
async def enter_counts(
    ctx: TenantCtxDep, count_id: UUID, body: CountedLines, _auth: AccountantDep, branch: BranchDep
):
    """
    Save counted quantities. The stock of this moment is kept beside each, so sales before and after
    the counting are allowed for. A value sent again unchanged keeps the stock it was first counted against.
    """
    async with ctx.transaction() as conn:
        count = await _count_row(conn, branch, count_id, lock=True)
        _require_open(count)
        for entry in body.lines:
            line = await conn.fetchrow(
                """
                SELECT l.id, l.counted_qty, p.unit, COALESCE(s.quantity, 0) AS stock
                  FROM tenant_data.stock_count_lines l
                  JOIN tenant_data.products p ON p.id = l.product_id
                  LEFT JOIN tenant_data.stock_levels s ON s.product_id = p.id AND s.branch_id = $3
                 WHERE l.count_id = $1 AND l.product_id = $2
                """,
                count_id, entry.product_id, count["branch_id"],
            )
            if line is None:
                raise HTTPException(status_code=404, detail="Product is not in this stock count")
            if entry.counted_qty == line["counted_qty"]:
                continue
            if entry.counted_qty is not None:
                require_qty(line["unit"], entry.counted_qty)
            await conn.execute(
                "UPDATE tenant_data.stock_count_lines SET counted_qty = $2, expected_qty = $3 WHERE id = $1",
                line["id"], entry.counted_qty, None if entry.counted_qty is None else line["stock"],
            )
        return await _count_detail(conn, count_id)


async def _close_count(conn, count_id: UUID, status: str, auth) -> None:
    await conn.execute(
        "UPDATE tenant_data.stock_counts SET status = $2, closed_by = $3, closed_at = now() WHERE id = $1",
        count_id, status, UUID(str(auth["uid"])),
    )


@router.post("/counts/{count_id}/approve")
async def approve_count(ctx: TenantCtxDep, count_id: UUID, auth: ManagerDep, branch: BranchDep):
    """Write the differences as stock movements with reason `count` and post them. Uncounted lines stay."""
    async with ctx.transaction() as conn:
        count = await _count_row(conn, branch, count_id, lock=True)
        if count["status"] == "approved":
            return await _count_detail(conn, count_id)
        _require_open(count)
        lines = await conn.fetch(
            """
            SELECT product_id, counted_qty - expected_qty AS difference
              FROM tenant_data.stock_count_lines
             WHERE count_id = $1 AND counted_qty <> expected_qty
             ORDER BY product_id
            """,
            count_id,
        )
        ids = [line["product_id"] for line in lines]
        await lock_products(conn, ids)
        levels = await lock_levels(conn, count["branch_id"], ids)
        # Read after the lock, so that a delivery just made is in the average.
        products = {
            p["id"]: p for p in await conn.fetch(
                "SELECT id, sku, wac_cost, buy_price FROM tenant_data.products WHERE id = ANY($1::uuid[])", ids
            )
        }
        movements = []
        for line in lines:
            product, difference = products[line["product_id"]], line["difference"]
            if levels[line["product_id"]] + difference < 0:
                raise HTTPException(
                    status_code=409,
                    detail=f"{product['sku']}: more has left the branch than the count leaves. Count it again.",
                )
            unit_cost = None
            if difference > 0:
                unit_cost = _default_cost(product)
                if unit_cost is None:
                    raise HTTPException(
                        status_code=422,
                        detail=f"{product['sku']}: no average cost or buy price. Set its buy price first.",
                    )
            try:
                movement = await record_movement(
                    conn, ctx, count["branch_id"], product["id"], "in" if difference > 0 else "out",
                    abs(difference), "stock_count", count_id, None, unit_cost=unit_cost, reason_code="count",
                )
            except HTTPException as error:
                if error.detail != serials.NUMBERS_NEEDED:
                    raise
                raise HTTPException(
                    status_code=409,
                    detail=f"{product['sku']}: cancel this count, write off the missing serial numbers, then count again.",
                )
            movements.append((product["sku"], movement))
        for sku, movement in movements:
            await post_stock(
                conn, ctx, movement, STOCK_LOSS, f"{sku}: stock count", created_by=auth["uid"]
            )
        await _close_count(conn, count_id, "approved", auth)
        return await _count_detail(conn, count_id)


@router.post("/counts/{count_id}/cancel")
async def cancel_count(ctx: TenantCtxDep, count_id: UUID, auth: ManagerDep, branch: BranchDep):
    async with ctx.transaction() as conn:
        _require_open(await _count_row(conn, branch, count_id, lock=True))
        await _close_count(conn, count_id, "cancelled", auth)
        return await _count_detail(conn, count_id)
