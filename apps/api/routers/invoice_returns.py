"""Sales returns and credit notes on invoices."""
from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal
from uuid import UUID, uuid4

import asyncpg
from fastapi import APIRouter, HTTPException

from schemas import CreditNoteOut, SalesReturnCreate, SalesReturnLineCreate
from core.clock import shop_now, shop_today
from core.tenant_context import TenantCtxDep
from core.dependencies import BranchDep, StaffDep
from services.buyer import buyer_number
from services.invoice_lines import (
    _earlier_refund,
    _insert_refund,
    _line_subtotal,
    _money,
    _restock_at_sale_cost,
    line_discounts,
)
from services.ledger import post_sale
from services.payment_settlement import refund_due, request_id_used
from services import serials
from services.stock import lock_products, request_id_conflicts, same_qty
from services.units import require_qty

router = APIRouter(prefix="/v1/tenant/invoices", tags=["invoices"])

# A sale's stored total may be this far from the sum of its lines (the till's checks allow it).
_TOTAL_SLACK = Decimal("0.03")


def _allocate_return_item(
    item: SalesReturnLineCreate,
    lines: list[asyncpg.Record],
    returned_by_line: dict[UUID, Decimal],
    returned_money: dict[UUID, tuple[Decimal, Decimal]],
) -> list[dict]:
    """Share a returned quantity over the invoice's lines of that product.

    returned_money maps a line to the (taxable, VAT) earlier returns gave back. The return
    that empties a line gives back what is left of both, so returns sum to what was sold.
    Both dicts are updated, for the next item of the same return.
    """
    if lines:
        left = sum(
            (Decimal(str(line["qty"])) - returned_by_line.get(line["id"], Decimal("0")) for line in lines), Decimal("0")
        )
        require_qty(lines[0]["unit"], item.qty, left)
    remaining_to_return = item.qty
    allocations = []
    for line in lines:
        sold_qty = Decimal(str(line["qty"]))
        available_qty = sold_qty - returned_by_line.get(line["id"], Decimal("0"))
        allocated_qty = min(remaining_to_return, available_qty)
        if allocated_qty <= 0:
            continue

        unit_price = Decimal(str(line["unit_price"]))
        vat_rate = Decimal(str(line["vat_rate_pct"]))
        done_taxable, done_vat = returned_money.get(line["id"], (Decimal("0"), Decimal("0")))
        # Returns made before amounts were rounded may have given back slightly more.
        taxable = max(Decimal("0"), _line_subtotal(line) - done_taxable)
        vat = max(Decimal("0"), Decimal(str(line["vat_amount"])) - done_vat)
        if allocated_qty < available_qty:
            taxable = min(taxable, _money(_line_subtotal(line) * allocated_qty / sold_qty))
            vat = min(vat, _money(Decimal(str(line["vat_amount"])) * allocated_qty / sold_qty))
        returned_money[line["id"]] = (done_taxable + taxable, done_vat + vat)
        allocations.append({
            "invoice_line_id": line["id"],
            "product_id": line["product_id"],
            "qty": allocated_qty,
            "unit_price": unit_price,
            "vat_rate_pct": vat_rate,
            "taxable_amount": taxable,
            "vat_amount": vat,
            "total_amount": taxable + vat,
        })
        returned_by_line[line["id"]] = (
            returned_by_line.get(line["id"], Decimal("0")) + allocated_qty
        )
        remaining_to_return -= allocated_qty
        if remaining_to_return == 0:
            break

    if remaining_to_return > 0:
        raise HTTPException(
            status_code=400,
            detail=f"Return quantity exceeds the unreturned quantity for product {item.product_id}",
        )
    return allocations


def _apply_return_discount(allocations: list[dict], line_terms: dict[UUID, dict]) -> Decimal:
    """
    Give back the discount each line carried on its 6.3 line, pro rata by quantity.
    line_terms maps invoice_line_id to qty, share (from line_discounts), and what
    earlier credit notes already returned (returned_qty, returned_discount).
    The return that empties a line takes whatever share is left, so returns sum to the share.
    """
    used_qty: dict[UUID, Decimal] = {}
    used_discount: dict[UUID, Decimal] = {}
    total = Decimal("0")
    for allocation in allocations:
        line_id = allocation["invoice_line_id"]
        terms = line_terms[line_id]
        qty = allocation["qty"]
        done_qty = terms["returned_qty"] + used_qty.get(line_id, Decimal("0"))
        done_discount = terms["returned_discount"] + used_discount.get(line_id, Decimal("0"))
        if done_qty + qty >= terms["qty"]:
            # Notes written before the per-line split may have given back more than the share.
            discount = max(Decimal("0"), terms["share"] - done_discount)
        else:
            discount = (terms["share"] * qty / terms["qty"]).quantize(
                Decimal("0.0001"), rounding=ROUND_HALF_UP
            )
        used_qty[line_id] = used_qty.get(line_id, Decimal("0")) + qty
        used_discount[line_id] = used_discount.get(line_id, Decimal("0")) + discount
        allocation["discount_amount"] = discount
        allocation["total_amount"] -= discount
        total += discount
    return total


async def _rounding_left(conn, invoice) -> Decimal:
    """The invoice's bill rounding that no earlier return has taken back."""
    rounding = Decimal(str(invoice.get("rounding") or 0))
    if not rounding:
        return rounding
    # A credit note's total is its lines, less the discount, plus the rounding it took back.
    taken_back = await conn.fetchval(
        """
        SELECT COALESCE(SUM(total_adjustment - adjustment_amount_taxable - adjustment_amount_vat
                            + discount_amount), 0)
        FROM tenant_data.credit_notes WHERE invoice_id = $1
        """,
        invoice["id"],
    )
    return rounding - Decimal(str(taken_back))


@router.post("/returns", response_model=CreditNoteOut, status_code=201)
async def create_sales_return(ctx: TenantCtxDep, body: SalesReturnCreate, _auth: StaffDep, branch: BranchDep):
    """
    Creates a Sales Return (Mushak 6.7) and generates a Credit Note.
    Decreases the invoice's balance_due and records stock reversal. With `refund`, what the
    customer has then paid too much is given back in the same transaction.
    """
    async with request_id_conflicts(), ctx.transaction() as conn:
        invoice = await conn.fetchrow(
            """
            SELECT id, branch_id, invoice_no, buyer_name_en, buyer_name_bn, buyer_bin, buyer_nid, buyer_tin,
                   total_amount, amount_paid, discount, rounding, status
            FROM tenant_data.invoices WHERE id = $1 FOR UPDATE
            """,
            body.invoice_id,
        )
        if not invoice:
            raise HTTPException(status_code=404, detail="Invoice not found")
        if invoice.get("branch_id"):
            await branch.check_access(conn, invoice["branch_id"])
        earlier = await _earlier_return(conn, body, invoice)
        if earlier:
            return CreditNoteOut(**dict(earlier))
        if invoice["status"] in ("draft", "cancelled"):
            raise HTTPException(status_code=400, detail="Only finalized invoices can be returned")

        invoice_lines = await conn.fetch(
            """
            SELECT id, qty, vat_amount, line_total, discount_share
            FROM tenant_data.invoice_lines WHERE invoice_id = $1 ORDER BY id
            """,
            body.invoice_id,
        )
        prior_returns = await conn.fetch(
            """
            SELECT invoice_line_id, COALESCE(SUM(qty), 0) AS returned_qty,
                   COALESCE(SUM(taxable_amount), 0) AS returned_taxable,
                   COALESCE(SUM(vat_amount), 0) AS returned_vat,
                   COALESCE(SUM(discount_amount), 0) AS returned_discount
            FROM tenant_data.credit_note_lines
            WHERE invoice_id = $1
            GROUP BY invoice_line_id
            """,
            body.invoice_id,
        )
        returned_by_line = {
            row["invoice_line_id"]: Decimal(str(row["returned_qty"])) for row in prior_returns
        }
        returned_money = {
            row["invoice_line_id"]: (Decimal(str(row["returned_taxable"])), Decimal(str(row["returned_vat"])))
            for row in prior_returns
        }
        prior_by_line = {row["invoice_line_id"]: row for row in prior_returns}
        # The same shares as the 6.3 lines, so returns undo the discount exactly.
        shares, vat_after_discount = line_discounts(invoice_lines, Decimal(str(invoice["discount"] or 0)))
        line_terms = {}
        for line, share in zip(invoice_lines, shares, strict=True):
            prior = prior_by_line.get(line["id"])
            line_terms[line["id"]] = {
                "qty": Decimal(str(line["qty"])),
                "share": share,
                "returned_qty": Decimal(str(prior["returned_qty"])) if prior else Decimal("0"),
                "returned_discount": Decimal(str(prior["returned_discount"])) if prior else Decimal("0"),
            }

        allocations: list[dict] = []
        total_taxable = Decimal("0")
        total_vat = Decimal("0")
        for item in body.items:
            lines = await conn.fetch(
                """
                SELECT l.id, l.product_id, l.qty, l.unit_price, l.vat_rate_pct, l.vat_amount, l.line_total, p.unit
                FROM tenant_data.invoice_lines l
                JOIN tenant_data.products p ON p.id = l.product_id
                WHERE l.invoice_id = $1 AND l.product_id = $2 AND ($3::uuid IS NULL OR l.id = $3)
                ORDER BY l.created_at, l.pack_id IS NOT NULL, l.id
                """,
                body.invoice_id,
                item.product_id,
                item.invoice_line_id,
            )
            item_allocations = _allocate_return_item(item, lines, returned_by_line, returned_money)
            allocations.extend(item_allocations)
            total_taxable += sum(
                (allocation["taxable_amount"] for allocation in item_allocations), Decimal("0")
            )
            total_vat += sum(
                (allocation["vat_amount"] for allocation in item_allocations), Decimal("0")
            )

        discount_amount = _apply_return_discount(allocations, line_terms)
        total_adjustment = total_taxable + total_vat - discount_amount
        remaining = Decimal(str(invoice["total_amount"]))
        rounding_left = await _rounding_left(conn, invoice)
        if all(returned_by_line.get(l["id"]) == Decimal(str(l["qty"])) for l in invoice_lines):
            # Everything is back, so the invoice must end at exactly 0.
            total_adjustment += rounding_left
            slack = remaining - total_adjustment
            if slack and abs(slack) <= _TOTAL_SLACK:
                allocations[-1]["taxable_amount"] += slack
                allocations[-1]["total_amount"] += slack
                total_taxable += slack
                total_adjustment += slack
        elif 0 < total_adjustment - remaining <= -rounding_left:
            # The bill was rounded down by more than the lines that stay are worth: this much of the
            # rounding goes back now, or these goods could not be returned.
            total_adjustment = remaining
        if total_adjustment > remaining:
            raise HTTPException(status_code=400, detail="Return exceeds the remaining invoice total")

        await lock_products(conn, [allocation["product_id"] for allocation in allocations])

        note_no = f"CN-{shop_now().strftime('%Y%m%d')}-{uuid4().hex[:8].upper()}"
        cn_row = await conn.fetchrow(
            """
            INSERT INTO tenant_data.credit_notes (
                tenant_id, invoice_id, note_no, reason,
                adjustment_amount_taxable, adjustment_amount_vat, discount_amount, total_adjustment,
                request_id
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
            RETURNING *
            """,
            ctx.tenant_id,
            body.invoice_id,
            note_no,
            body.reason,
            total_taxable,
            total_vat,
            discount_amount,
            total_adjustment,
            body.request_id,
        )

        for allocation in allocations:
            await conn.execute(
                """
                INSERT INTO tenant_data.credit_note_lines (
                    tenant_id, credit_note_id, invoice_id, invoice_line_id, product_id, qty,
                    unit_price, vat_rate_pct, taxable_amount, vat_amount, discount_amount, total_amount
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12)
                """,
                ctx.tenant_id,
                cn_row["id"],
                body.invoice_id,
                allocation["invoice_line_id"],
                allocation["product_id"],
                allocation["qty"],
                allocation["unit_price"],
                allocation["vat_rate_pct"],
                allocation["taxable_amount"],
                allocation["vat_amount"],
                allocation["discount_amount"],
                allocation["total_amount"],
            )
            await _restock_at_sale_cost(
                conn, ctx, body.invoice_id, allocation["product_id"], allocation["qty"],
                "return", cn_row["id"], f"Sales Return: {note_no}",
                branch_id=invoice.get("branch_id"),
            )

        back: dict[UUID, Decimal] = {}
        for allocation in allocations:
            line_id = allocation["invoice_line_id"]
            back[line_id] = back.get(line_id, Decimal("0")) + allocation["qty"]
        await serials.give_back(
            conn, ctx, back, {i: line_terms[i]["qty"] - returned_by_line[i] for i in back},
            serials.clean(n for item in body.items for n in item.serials or []),
        )
        await _write_credit_note_vat_lines(conn, ctx, note_no, invoice, allocations, vat_after_discount)
        await post_sale(
            conn, ctx, ref_type="credit_note", ref_id=cn_row["id"], total=total_adjustment, vat=total_vat,
            entry_date=shop_today(), movements="return", text=f"Return {note_no}",
            branch_id=invoice["branch_id"], created_by=_auth.get("uid"), back=True,
        )

        await conn.execute(
            """
            UPDATE tenant_data.invoices
            SET total_amount = total_amount - $1,
                balance_due = GREATEST(0, ROUND(total_amount - $1 - amount_paid, 2)),
                status = CASE
                    WHEN amount_paid = 0 THEN status
                    WHEN ROUND(total_amount - $1 - amount_paid, 2) <= 0 THEN 'paid'
                    ELSE 'partially_paid'
                END,
                updated_at = now()
            WHERE id = $2
            """,
            total_adjustment,
            body.invoice_id,
        )

        if body.refund:
            after = await conn.fetchrow(
                "SELECT total_amount, amount_paid FROM tenant_data.invoices WHERE id = $1", body.invoice_id
            )
            # Goods on an unpaid invoice only lower what is due: there is nothing to give back.
            if refund_due(after) > 0:
                await _insert_refund(
                    conn, ctx, invoice, refund_due(after), body.refund, _auth, branch, credit_note_id=cn_row["id"]
                )

    return CreditNoteOut(**dict(cn_row))


async def _write_credit_note_vat_lines(
    conn, ctx, note_no: str, invoice, allocations, vat_after_discount: bool
) -> None:
    """Mushak 6.7 lines for a credit note. Amounts are negative so the register nets the return off."""
    for allocation in allocations:
        await conn.execute(
            """
            INSERT INTO tenant_data.vat_sales_register_lines (
                tenant_id, mushak_form, invoice_no, invoice_date,
                buyer_name_en, description_en, qty, taxable_value, vat_amount,
                discount_amount, total_amount, buyer_name_bn, tin
            ) VALUES ($1, '6.7', $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12)
            """,
            ctx.tenant_id,
            note_no,
            shop_today(),
            invoice.get("buyer_name_en"),
            f"Return against invoice {invoice['invoice_no']}",
            -Decimal(str(allocation["qty"])),
            # As on the 6.3 line: after the discount when the VAT was worked out there.
            -(Decimal(str(allocation["taxable_amount"]))
              - (Decimal(str(allocation["discount_amount"])) if vat_after_discount else 0)),
            -Decimal(str(allocation["vat_amount"])),
            -Decimal(str(allocation["discount_amount"])),
            -Decimal(str(allocation["total_amount"])),
            invoice.get("buyer_name_bn"),
            buyer_number(invoice),
        )


async def _earlier_return(conn, body: SalesReturnCreate, invoice):
    """The credit note this return already made, if any. The caller holds the invoice lock."""
    refund = None
    if body.refund:
        refund = await _earlier_refund(conn, body.refund.request_id, body.invoice_id)
        if refund and not refund["credit_note_id"]:
            raise request_id_used()
    if not body.request_id:
        return refund and await conn.fetchrow(
            "SELECT * FROM tenant_data.credit_notes WHERE id = $1", refund["credit_note_id"]
        )

    note = await conn.fetchrow("SELECT * FROM tenant_data.credit_notes WHERE request_id = $1", body.request_id)
    if not note:
        if refund:
            raise request_id_used()
        return None
    if note["invoice_id"] != body.invoice_id or (refund and refund["credit_note_id"] != note["id"]):
        raise request_id_used()

    sent: dict[UUID, Decimal] = {}
    for item in body.items:
        sent[item.product_id] = sent.get(item.product_id, Decimal("0")) + item.qty
    rows = await conn.fetch(
        "SELECT product_id, SUM(qty) AS qty FROM tenant_data.credit_note_lines WHERE credit_note_id = $1"
        " GROUP BY product_id",
        note["id"],
    )
    returned = {row["product_id"]: row["qty"] for row in rows}
    if returned.keys() != sent.keys() or not all(same_qty(returned[p], sent[p]) for p in sent):
        raise request_id_used()

    if body.refund and not refund:
        # The first answer made no refund with this id. That is right only if nothing was due back.
        refunded = await conn.fetchval(
            "SELECT 1 FROM tenant_data.invoice_refunds WHERE credit_note_id = $1", note["id"]
        )
        if refunded or refund_due(invoice) > 0:
            raise request_id_used()
    return note
