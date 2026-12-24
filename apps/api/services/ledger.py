"""Posting to the ledger. Every event is one journal whose debits equal its credits.

Post last in a transaction: ledger rows are audited, and the audit trigger locks the whole shop
until commit, so no product or stock level may be locked after it.
"""

from __future__ import annotations

from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from uuid import UUID, uuid4

ZERO = Decimal("0")

RECEIVABLE = "1100"
INVENTORY = "1200"
BETWEEN_BRANCHES = "1900"
VAT_PAYABLE = "2200"
ADVANCES = "2300"
SALES = "4000"
COST_OF_GOODS = "5000"

# The accounts tenant_data.provision_system_accounts (049) gives every shop.
SYSTEM_CODES = (
    "1000", "1001", "1002", "1003", RECEIVABLE, INVENTORY, "1300", BETWEEN_BRANCHES, "2100", VAT_PAYABLE,
    ADVANCES, "3000", SALES, COST_OF_GOODS, "5001", "5002",
)

_MONEY_ACCOUNTS = {
    "bank": "1001", "check": "1001",
    "bkash": "1002", "nagad": "1002", "rocket": "1002",
    "card": "1003", "sslcommerz": "1003",
}


class LedgerError(Exception):
    """This journal may not be written. The caller's transaction must roll back."""


def money_account(method: str) -> str:
    return _MONEY_ACCOUNTS.get(method, "1000")


def _stored(value) -> Decimal:
    """As a NUMERIC(18, 4) column rounds it."""
    return Decimal(str(value)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)


def _line(code: str, amount: Decimal, text: str, branch_id: UUID | None) -> tuple:
    """A line from a signed amount: above zero is a debit, below zero a credit."""
    return code, max(amount, ZERO), max(-amount, ZERO), text, branch_id


async def post(
    conn, ctx, *, ref_type: str, ref_id: UUID, entry_date: date, lines: list[tuple],
    branch_id: UUID | None = None, created_by: UUID | None = None,
) -> UUID | None:
    """Write one journal and return its id, or None when every line is zero.

    A line is (account_code, debit, credit, description), and may name its own branch as a fifth
    value. When a journal touches several branches, lines on 1900 make each of them balance.
    """
    rows = []
    by_branch: dict[UUID | None, Decimal] = {}
    for code, debit, credit, text, *own_branch in lines:
        debit, credit = _stored(debit), _stored(credit)
        if debit < 0 or credit < 0 or (debit and credit):
            raise LedgerError(f"A line on {code} needs a debit or a credit, not {debit} and {credit}")
        if not debit and not credit:
            continue
        branch = own_branch[0] if own_branch else branch_id
        rows.append((code, debit, credit, text, branch))
        by_branch[branch] = by_branch.get(branch, ZERO) + debit - credit
    if sum(by_branch.values(), ZERO):
        raise LedgerError(f"The debits and credits of this {ref_type} differ by {sum(by_branch.values(), ZERO)}")
    if not rows:
        return None
    rows += [_line(BETWEEN_BRANCHES, -net, "Between branches", branch) for branch, net in by_branch.items() if net]

    codes = sorted({row[0] for row in rows})
    found = await conn.fetch(
        "SELECT code FROM tenant_data.accounts WHERE tenant_id = $1 AND code = ANY($2::text[])",
        ctx.tenant_id, codes,
    )
    missing = set(codes) - {row["code"] for row in found}
    if missing:
        raise LedgerError(f"This shop has no account {', '.join(sorted(missing))}")

    journal_id = uuid4()
    await conn.execute(
        """
        INSERT INTO tenant_data.ledger_entries (
            tenant_id, journal_id, entry_date, reference_type, reference_id, created_by,
            account_code, debit, credit, description, branch_id
        )
        SELECT $1, $2, $3, $4, $5, $6, l.code, l.debit, l.credit, l.description, l.branch_id
        FROM unnest($7::text[], $8::numeric[], $9::numeric[], $10::text[], $11::uuid[])
            AS l (code, debit, credit, description, branch_id)
        """,
        ctx.tenant_id, journal_id, entry_date, ref_type, ref_id, created_by,
        *(list(column) for column in zip(*rows)),
    )
    return journal_id


async def _movement_cost(conn, reference_type: str, reference_id: UUID) -> Decimal:
    cost = await conn.fetchval(
        """
        SELECT COALESCE(SUM(quantity * unit_cost), 0) AS movement_cost
        FROM tenant_data.stock_transactions
        WHERE reference_type = $1 AND reference_id = $2
        """,
        reference_type,
        reference_id,
    )
    return _stored(cost)


async def post_sale(
    conn, ctx, *, ref_type: str, ref_id: UUID, total, vat, entry_date: date, movements: str, text: str,
    branch_id: UUID | None, created_by: UUID | None = None, back: bool = False,
) -> None:
    """A sale and the cost of its goods, or with `back` a credit note or a cancelled invoice.

    `movements` is the reference type of the stock movements that carry the cost; they must be written
    already. Income is always the total less VAT: a till's total may be 0.01 away from its parts.
    """
    total, vat = _stored(total), _stored(vat)
    cost = await _movement_cost(conn, movements, ref_id)
    sign = -1 if back else 1
    amounts = (
        (RECEIVABLE, total), (VAT_PAYABLE, -vat), (SALES, vat - total), (COST_OF_GOODS, cost), (INVENTORY, -cost),
    )
    await post(
        conn, ctx, ref_type=ref_type, ref_id=ref_id, entry_date=entry_date, branch_id=branch_id,
        created_by=created_by, lines=[_line(code, sign * amount, text, branch_id) for code, amount in amounts],
    )


async def post_money(
    conn, ctx, *, ref_type: str, ref_id: UUID, method: str, amount, entry_date: date, against: str,
    branch_id: UUID | None, money_branch_id: UUID | None = None, created_by: UUID | None = None,
    refund: bool = False,
) -> None:
    """Money taken, or with `refund` given back. `against` is what it settles: 1100, or 2300 for an advance.

    `branch_id` is the invoice's branch and `money_branch_id` the one whose drawer the money is in,
    when they differ.
    """
    money_branch_id = money_branch_id or branch_id
    amount = -_stored(amount) if refund else _stored(amount)
    text = f"{ref_type.replace('_', ' ').capitalize()} ({method})"
    await post(
        conn, ctx, ref_type=ref_type, ref_id=ref_id, entry_date=entry_date, created_by=created_by,
        lines=[
            _line(money_account(method), amount, text, money_branch_id),
            _line(against, -amount, text, branch_id or money_branch_id),
        ],
    )
