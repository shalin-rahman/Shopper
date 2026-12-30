from collections.abc import Awaitable, Callable
from datetime import timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import TypeVar
from uuid import UUID

import asyncpg
from fastapi import HTTPException

from core.config import get_settings

T = TypeVar("T")

# A pending gateway payment holds its share of the invoice balance only this
# long. After that an abandoned checkout no longer blocks a new payment.
def payment_hold() -> timedelta:
    return timedelta(minutes=get_settings().payment_hold_minutes)


def _money(value) -> Decimal:
    """To 2 decimals, as refresh_invoice_balance (043) does. Old invoices hold 4."""
    return Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


async def reserve_invoice_payment(
    conn: asyncpg.Connection,
    invoice_id: UUID,
    amount: Decimal,
    currency: str,
) -> None:
    if currency != "BDT":
        raise HTTPException(
            status_code=400,
            detail="Invoice payments must use BDT",
        )

    invoice = await conn.fetchrow(
        """
        SELECT id, total_amount, status
        FROM tenant_data.invoices
        WHERE id = $1
        FOR UPDATE
        """,
        invoice_id,
    )
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    if invoice["status"] == "cancelled":
        raise HTTPException(status_code=400, detail="Cancelled invoices cannot be paid")
    if invoice["status"] == "draft":
        raise HTTPException(status_code=400, detail="Issue the invoice before taking payment")

    reserved = await conn.fetchval(
        """
        SELECT
            COALESCE((
                SELECT SUM(amount)
                FROM tenant_data.payments
                WHERE invoice_id = $1
                  AND (
                    status = 'completed'
                    OR (status = 'pending' AND created_at > now() - $2::interval)
                  )
            ), 0)
            +
            COALESCE((
                SELECT SUM(amount)
                FROM tenant_data.invoice_settlements
                WHERE invoice_id = $1
                  AND status = 'completed'
            ), 0)
            -
            -- Refunded money is free to pay again, as in refresh_invoice_balance (043).
            COALESCE((
                SELECT SUM(r.amount)
                FROM tenant_data.payment_refunds r
                JOIN tenant_data.payments p ON p.id = r.payment_id
                WHERE r.invoice_id = $1
                  AND p.status = 'completed'
            ), 0)
            -
            COALESCE((
                SELECT SUM(amount)
                FROM tenant_data.invoice_refunds
                WHERE invoice_id = $1
            ), 0)
        """,
        invoice_id,
        payment_hold(),
    )
    available = _money(Decimal(str(invoice["total_amount"])) - Decimal(str(reserved)))
    if available <= 0:
        raise HTTPException(status_code=400, detail="Invoice has no remaining balance")
    if _money(amount) > available:
        raise HTTPException(
            status_code=400,
            detail="Payment amount exceeds the remaining invoice balance",
        )


async def lock_invoice(conn: asyncpg.Connection, branch, invoice_id: UUID) -> asyncpg.Record:
    """Lock an invoice for a money write and check the caller may work at its branch."""
    invoice = await conn.fetchrow("SELECT * FROM tenant_data.invoices WHERE id = $1 FOR UPDATE", invoice_id)
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    if invoice["branch_id"]:
        await branch.check_access(conn, invoice["branch_id"])
    return invoice


async def drawer_branch(conn: asyncpg.Connection, branch, invoice) -> UUID:
    """The branch whose drawer takes or gives money for this locked invoice.

    Cashiers and accountants work only at the invoice's own branch, which lock_invoice checked.
    """
    if branch.staff_uid is not None and invoice["branch_id"]:
        return invoice["branch_id"]
    return await branch.resolve(conn)


async def settle_invoice(
    conn: asyncpg.Connection,
    invoice_id: UUID,
    amount: Decimal,
    payment_method: str,
    source: str,
    request_id: UUID,
    received_by: UUID,
    reference_no: str | None = None,
    collection_id: UUID | None = None,
) -> UUID | None:
    """Record money received on a locked invoice. Returns the settlement's id, or None when this
    request was already recorded. The caller posts it to the ledger.

    The balance and status follow by trigger.
    """
    earlier = await conn.fetchrow(
        """
        SELECT invoice_id, collection_id FROM tenant_data.invoice_settlements
        WHERE source = $1 AND source_reference = $2
        """,
        source,
        str(request_id),
    )
    if earlier:
        if earlier["invoice_id"] != invoice_id or earlier["collection_id"] != collection_id:
            raise request_id_used()
        return None
    await reserve_invoice_payment(conn, invoice_id, amount, "BDT")
    return await conn.fetchval(
        """
        INSERT INTO tenant_data.invoice_settlements (
            tenant_id, invoice_id, amount, payment_method, source, source_reference,
            collection_id, received_by, reference_no
        ) VALUES (tenant_data.app_tenant_id(), $1, $2, $3, $4, $5, $6, $7, $8)
        RETURNING id
        """,
        invoice_id,
        amount,
        payment_method,
        source,
        str(request_id),
        collection_id,
        received_by,
        reference_no,
    )


async def reverse_settlement(conn: asyncpg.Connection, settlement) -> None:
    """Take one payment off its invoice. The balance and status follow by trigger."""
    invoice = await conn.fetchrow(
        "SELECT status, amount_paid FROM tenant_data.invoices WHERE id = $1 FOR UPDATE", settlement["invoice_id"]
    )
    if invoice["status"] == "cancelled":
        raise HTTPException(status_code=409, detail="The invoice is cancelled")
    if _money(invoice["amount_paid"]) < _money(settlement["amount"]):
        raise HTTPException(status_code=409, detail="Money from this payment was already given back")
    await conn.execute(
        "UPDATE tenant_data.invoice_settlements SET status = 'reversed' WHERE id = $1", settlement["id"]
    )


def request_id_used() -> HTTPException:
    return HTTPException(status_code=409, detail="This request id was already used for something else")


async def once_per_request(request_id: UUID | None, write: Callable[[], Awaitable[T]]) -> T:
    """Run `write`, one whole transaction that first looks for the row this request already made.

    When an equal request got in at the same moment, a unique index refuses this one. The second
    run then finds the saved row and answers from it. Any unique index may be the one that
    refuses: the same payment also has the same payment number.
    """
    try:
        return await write()
    except asyncpg.exceptions.UniqueViolationError:
        if request_id is None:
            raise
    return await write()


def refund_due(invoice) -> Decimal:
    """What the shop holds above the invoice total."""
    over = Decimal(str(invoice["amount_paid"] or 0)) - Decimal(str(invoice["total_amount"]))
    return max(Decimal("0"), _money(over))


async def late_settlement_problem(
    conn: asyncpg.Connection,
    invoice_id: UUID,
    amount: Decimal,
) -> str | None:
    """Say why a gateway payment about to complete needs a person to look at it.

    The gateway has already taken the money, so the payment is still recorded.
    This only flags an invoice that was cancelled meanwhile, or one this payment
    would overpay. Call it before marking the payment completed.
    """
    invoice = await conn.fetchrow(
        """
        SELECT status, total_amount, amount_paid
        FROM tenant_data.invoices
        WHERE id = $1
        FOR UPDATE
        """,
        invoice_id,
    )
    if not invoice:
        return None
    if invoice["status"] == "cancelled":
        return "invoice_cancelled"
    paid = Decimal(str(invoice["amount_paid"] or 0))
    if _money(paid + amount - Decimal(str(invoice["total_amount"]))) > 0:
        return "overpayment"
    return None
