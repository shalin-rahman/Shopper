"""Stock per branch.

Every stock change goes through here. stock_levels holds the quantity per branch;
a trigger keeps products.stock_quantity equal to the sum across branches.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

import asyncpg
from fastapi import HTTPException

from services import serials
from services.payment_settlement import request_id_used

# Types that add stock. 'adjustment' is signed by its qty; every other type takes stock.
_INWARD_TYPES = frozenset({"in", "receive", "return_in", "gift_in", "transfer_in"})


def return_items(items: list[dict]) -> list[tuple[UUID, Decimal]]:
    """Parse untyped {product_id, qty} items. Merges repeats and sorts by product so row locks come in order."""
    totals: dict[UUID, Decimal] = {}
    try:
        for item in items:
            product_id = UUID(str(item["product_id"]))
            qty = Decimal(str(item["qty"]))
            if not qty.is_finite() or qty <= 0:
                raise ValueError
            totals[product_id] = totals.get(product_id, Decimal("0")) + qty
    except (KeyError, TypeError, ValueError, ArithmeticError):
        raise HTTPException(status_code=400, detail="Each item needs a product_id and a qty above 0")
    return sorted(totals.items())


def return_serials(items: list[dict]) -> dict[UUID, list[str]]:
    """The serial numbers in the items of `return_items`, by product."""
    found: dict[UUID, list[str]] = {}
    for item in items:
        numbers = item.get("serials") or []
        if not isinstance(numbers, list) or len(numbers) > 1000:
            raise HTTPException(status_code=400, detail="The serial numbers of an item are a list")
        found.setdefault(UUID(str(item["product_id"])), []).extend(numbers)
    return {product_id: serials.clean(numbers) for product_id, numbers in found.items()}


async def main_branch_id(conn) -> UUID:
    branch_id = await conn.fetchval(
        "SELECT id FROM tenant_data.branches WHERE is_main"
    )
    if branch_id is None:
        raise HTTPException(status_code=500, detail="Tenant has no main branch")
    return branch_id


async def lock_products(conn, product_ids) -> None:
    """Lock product rows in id order before any stock write.

    The stock_levels trigger updates the product row, so a path that skips this
    lock takes the stock row first and the product second, which is the
    opposite order to a sale and can deadlock with it.
    """
    ids = sorted(set(product_ids))
    if ids:
        await conn.fetch(
            "SELECT id FROM tenant_data.products WHERE id = ANY($1::uuid[]) ORDER BY id FOR UPDATE",
            ids,
        )


async def lock_levels(conn, branch_id: UUID, product_ids: list[UUID]) -> dict[UUID, Decimal]:
    """Lock the branch's rows for these products, in product order. A missing row counts as 0."""
    ordered = sorted(set(product_ids))
    rows = await conn.fetch(
        """
        SELECT product_id, quantity
        FROM tenant_data.stock_levels
        WHERE branch_id = $1 AND product_id = ANY($2::uuid[])
        ORDER BY product_id
        FOR UPDATE
        """,
        branch_id,
        ordered,
    )
    levels = {product_id: Decimal("0") for product_id in ordered}
    levels.update({row["product_id"]: Decimal(str(row["quantity"])) for row in rows})
    return levels


async def change_stock(conn, ctx, branch_id: UUID, product_id: UUID, delta: Decimal) -> None:
    if delta >= 0:
        await conn.execute(
            """
            INSERT INTO tenant_data.stock_levels (tenant_id, branch_id, product_id, quantity)
            VALUES ($1, $2, $3, $4)
            ON CONFLICT (branch_id, product_id) DO UPDATE
            SET quantity = tenant_data.stock_levels.quantity + EXCLUDED.quantity, updated_at = now()
            """,
            ctx.tenant_id,
            branch_id,
            product_id,
            delta,
        )
        return
    left = await conn.fetchval(
        """
        UPDATE tenant_data.stock_levels
        SET quantity = quantity + $3, updated_at = now()
        WHERE branch_id = $1 AND product_id = $2 AND quantity + $3 >= 0
        RETURNING quantity
        """,
        branch_id,
        product_id,
        delta,
    )
    if left is None:
        raise HTTPException(status_code=409, detail="Insufficient stock at branch")


def _signed(transaction_type: str, qty: Decimal) -> Decimal:
    if transaction_type == "adjustment" or transaction_type in _INWARD_TYPES:
        return qty
    return -qty


async def record_movement(
    conn,
    ctx,
    branch_id: UUID,
    product_id: UUID,
    transaction_type: str,
    qty: Decimal,
    reference_type: str | None,
    reference_id: UUID | None,
    notes: str | None,
    unit_cost: Decimal | None = None,
    reason_code: str | None = None,
    request_id: UUID | None = None,
    paid_by: str | None = None,
    paid_amount: Decimal | None = None,
    at: datetime | None = None,
    numbered: int = 0,
    allow_missing: bool = False,
) -> Any:
    """Change the branch level, then log the movement. Returns the stock_transactions row.

    The level changes first so a shortage raises 409 before anything is written. `at` dates a movement
    of an earlier sale like the sale, for the books and reports that read `created_at`.

    `numbered`: how many of the pieces had a serial number in stock, which the caller took out before. The
    others must be pieces without one, unless the goods have already left (`allow_missing`).
    """
    signed = _signed(transaction_type, qty)
    await change_stock(conn, ctx, branch_id, product_id, signed)
    if signed < 0 and -signed > numbered and not allow_missing:
        await serials.check_left(conn, branch_id, product_id)
    return await conn.fetchrow(
        """
        INSERT INTO tenant_data.stock_transactions (
            tenant_id, branch_id, product_id, transaction_type, quantity, unit_cost,
            reference_type, reference_id, notes, reason_code, request_id, paid_by,
            paid_amount, created_at
        ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, COALESCE($14, now()))
        RETURNING *
        """,
        ctx.tenant_id,
        branch_id,
        product_id,
        transaction_type,
        qty,
        unit_cost,
        reference_type,
        reference_id,
        notes,
        reason_code,
        request_id,
        paid_by,
        paid_amount,
        at,
    )


def same_qty(stored: Decimal, sent: Decimal) -> bool:
    """Quantities are stored to 4 decimals."""
    return abs(stored - sent) <= Decimal("0.00005")


async def earlier_movement(
    conn, request_id: UUID | None, branch_id: UUID, product_id: UUID, transaction_type: str,
    qty: Decimal, reason_code: str,
) -> Any:
    """The movement this request already made, if any. The caller holds the product lock."""
    if request_id is None:
        return None
    row = await conn.fetchrow("SELECT * FROM tenant_data.stock_transactions WHERE request_id = $1", request_id)
    if row and not (
        (row["branch_id"], row["product_id"], row["transaction_type"], row["reason_code"])
        == (branch_id, product_id, transaction_type, reason_code)
        and same_qty(row["quantity"], qty)
    ):
        raise request_id_used()
    return row


@asynccontextmanager
async def request_id_conflicts():
    """Put around the transaction. Equal requests wait for each other on a row lock, so a unique
    violation means that two different ones sent the same id at the same moment."""
    try:
        yield
    except asyncpg.exceptions.UniqueViolationError:
        raise request_id_used()
