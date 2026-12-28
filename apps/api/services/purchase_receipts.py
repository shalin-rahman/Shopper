"""Goods of a purchase order that arrive: what they cost in stock, and the supplier's invoice that came with them."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from uuid import UUID

_PAISA = Decimal("0.01")
_STORED = Decimal("0.0001")
_ZERO = Decimal("0")


@dataclass
class ReceivedLine:
    po_line_id: UUID
    product_id: UUID
    qty: Decimal
    goods_value: Decimal
    # The order's own price of one unit. `unit_cost` is what it costs the shop once all is counted.
    price: Decimal
    vat_rate: Decimal | None = None
    vat_amount: Decimal = _ZERO
    other_cost: Decimal = _ZERO
    unit_cost: Decimal = _ZERO


def goods_value(line_total: Decimal, qty: Decimal, before_qty: Decimal, before_value: Decimal, arrived: Decimal,
                decimals: int) -> Decimal:
    """What part of a line's total the goods that arrived are worth. The last ones take what is left."""
    left = line_total - before_value
    if before_qty + arrived >= qty:
        return left
    so_far = (line_total * (before_qty + arrived) / qty).quantize(Decimal(1).scaleb(-decimals), rounding=ROUND_HALF_UP)
    return min(max(so_far - before_value, _ZERO), left)


def share_cost(total: Decimal, weights: list[Decimal]) -> list[Decimal]:
    """`total` over the lines by weight, in whole paisa, with nothing lost and no part below 0."""
    whole = sum(weights)
    parts, seen, given = [], _ZERO, _ZERO
    for weight in weights:
        seen += weight
        so_far = total if seen == whole else (total * seen / whole).quantize(_PAISA, rounding=ROUND_HALF_UP)
        parts.append(so_far - given)
        given = so_far
    return parts


def set_costs(lines: list[ReceivedLine], other_cost: Decimal, vat_claimed: bool) -> None:
    """Share the other cost by value (by quantity when all goods were free) and work out each unit cost.

    VAT that the shop cannot claim back is part of what the goods cost.
    """
    weights = [line.goods_value for line in lines]
    if not any(weights):
        weights = [line.qty for line in lines]
    for line, part in zip(lines, share_cost(other_cost, weights), strict=True):
        line.other_cost = part
        extra = part if vat_claimed else part + line.vat_amount
        line.unit_cost = (line.price + extra / line.qty).quantize(_STORED, rounding=ROUND_HALF_UP)


async def is_vat_registered(conn, tenant_id: UUID) -> bool:
    return bool(await conn.fetchval(
        "SELECT vat_registered FROM platform.tenant_settings WHERE tenant_id = $1", tenant_id
    ))


async def save_receipt(
    conn, ctx, *, po_id: UUID, branch_id: UUID | None, lines: list[ReceivedLine], invoice_date: date,
    invoice_no: str | None = None, other_cost: Decimal = _ZERO, vat_entered: bool = False, vat_claimed: bool = False,
    request_id: UUID | None = None, created_by: UUID | None = None,
) -> UUID:
    """The paper of one arrival, and the quantities on the order's lines. The products are locked already."""
    receipt_id = await conn.fetchval(
        """
        INSERT INTO tenant_data.purchase_receipts (
            tenant_id, po_id, branch_id, supplier_invoice_no, supplier_invoice_date, other_cost,
            vat_entered, vat_claimed, request_id, created_by
        ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10) RETURNING id
        """,
        ctx.tenant_id, po_id, branch_id, invoice_no, invoice_date, other_cost,
        vat_entered, vat_claimed, request_id, created_by,
    )
    for line in lines:
        await conn.execute(
            """
            INSERT INTO tenant_data.purchase_receipt_lines (
                tenant_id, receipt_id, po_line_id, product_id, qty, goods_value, vat_rate, vat_amount,
                other_cost, unit_cost
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10)
            """,
            ctx.tenant_id, receipt_id, line.po_line_id, line.product_id, line.qty, line.goods_value,
            line.vat_rate, line.vat_amount, line.other_cost, line.unit_cost,
        )
        await conn.execute(
            "UPDATE tenant_data.po_lines SET received_qty = received_qty + $1 WHERE id = $2",
            line.qty, line.po_line_id,
        )
    return receipt_id
