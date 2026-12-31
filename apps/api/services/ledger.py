"""Posting to the ledger. Every event is one journal whose debits equal its credits.

Post last in a transaction: ledger rows are audited, and the audit trigger locks the whole shop
until commit, so no product or stock level may be locked after it.
"""

from __future__ import annotations

from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from uuid import UUID, uuid4

from fastapi import HTTPException

from core.clock import shop_today

ZERO = Decimal("0")

RECEIVABLE = "1100"
INVENTORY = "1200"
BETWEEN_BRANCHES = "1900"
PAYABLE = "2100"
VAT_PAYABLE = "2200"
ADVANCES = "2300"
EQUITY = "3000"
SALES = "4000"
COST_OF_GOODS = "5000"
EXPENSES = "5001"
STOCK_LOSS = "5002"
INPUT_VAT = "1300"

# The accounts tenant_data.provision_system_accounts (055) gives every shop.
SYSTEM_CODES = (
    "1000", "1001", "1002", "1003", RECEIVABLE, INVENTORY, INPUT_VAT, BETWEEN_BRANCHES, PAYABLE, VAT_PAYABLE,
    ADVANCES, EQUITY, SALES, COST_OF_GOODS, EXPENSES, STOCK_LOSS,
)

_MONEY_ACCOUNTS = {
    "bank": "1001", "check": "1001",
    "bkash": "1002", "nagad": "1002", "rocket": "1002", "wallet": "1002",
    "card": "1003", "sslcommerz": "1003",
}


class LedgerError(Exception):
    """This journal may not be written. The caller's transaction must roll back."""


def money_account(method: str) -> str:
    return _MONEY_ACCOUNTS.get(method, "1000")


# Money paid these ways is in one of the shop's bank accounts.
BANK_METHODS = ("bank", "check", "card")


async def money_account_for(conn, ctx, method: str, bank_account_id: UUID | None = None) -> str:
    """The account the money is in: the named bank account, else the default one, else by the method."""
    if method not in BANK_METHODS:
        if bank_account_id:
            raise HTTPException(status_code=422, detail="A bank account is only for bank, check or card money")
        return money_account(method)
    if not bank_account_id:
        code = await conn.fetchval(
            "SELECT account_code FROM tenant_data.bank_accounts WHERE tenant_id = $1 AND is_default",
            ctx.tenant_id,
        )
        return code or money_account(method)
    account = await conn.fetchrow(
        "SELECT account_code, is_active FROM tenant_data.bank_accounts WHERE tenant_id = $1 AND id = $2",
        ctx.tenant_id, bank_account_id,
    )
    if not account:
        raise HTTPException(status_code=422, detail="This bank account is not one that takes money")
    if not account["is_active"]:
        raise HTTPException(status_code=422, detail="This bank account is closed")
    return account["account_code"]


def _stored(value) -> Decimal:
    """As a NUMERIC(18, 4) column rounds it."""
    return Decimal(str(value)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)


def signed_line(code: str, amount: Decimal, text: str, branch_id: UUID | None) -> tuple:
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
    rows += [
        signed_line(BETWEEN_BRANCHES, -net, "Between branches", branch) for branch, net in by_branch.items() if net
    ]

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
        *(list(column) for column in zip(*rows, strict=True)),
    )
    return journal_id


async def post_pair(
    conn, ctx, *, ref_type: str, ref_id: UUID, debit: str, credit: str, amount, text: str,
    branch_id: UUID | None, created_by: UUID | None = None, entry_date: date | None = None,
) -> None:
    """One amount from the `credit` account to the `debit` account, today unless dated."""
    await post(
        conn, ctx, ref_type=ref_type, ref_id=ref_id, entry_date=entry_date or shop_today(), branch_id=branch_id,
        created_by=created_by, lines=[(debit, amount, ZERO, text), (credit, ZERO, amount, text)],
    )


async def post_stock(
    conn, ctx, movement, against: str, text: str, *, ref_type: str | None = None, created_by: UUID | None = None,
    entry_date=None,
) -> None:
    """A stock_transactions row that is not part of a sale or an order, at the cost its trigger gave it."""
    inward = movement["transaction_type"] == "in"
    await post_pair(
        conn, ctx, ref_type=ref_type or ("stock_in" if inward else "stock_out"), ref_id=movement["id"],
        debit=INVENTORY if inward else against, credit=against if inward else INVENTORY,
        amount=movement["quantity"] * (movement["unit_cost"] or ZERO), text=text,
        branch_id=movement["branch_id"], created_by=created_by, entry_date=entry_date,
    )


async def post_receipt(
    conn, ctx, *, ref_type: str, ref_id: UUID, against: str, paid, value, text: str,
    branch_id: UUID | None, created_by: UUID | None = None, entry_date=None, vat=0,
) -> None:
    """Goods bought. They enter stock at `value`, the quantities times their unit costs of 4 decimals.

    `paid` is the money, in whole paisa. A box of 24 for 100 is worth 100.0008: the rest goes to 5002.
    `vat` is the part of `paid` that the shop claims back.
    """
    paid, value, vat = _stored(paid), _stored(value), _stored(vat)
    amounts = ((INVENTORY, value), (INPUT_VAT, vat), (against, -paid), (STOCK_LOSS, paid - vat - value))
    await post(
        conn, ctx, ref_type=ref_type, ref_id=ref_id, entry_date=entry_date or shop_today(), created_by=created_by,
        lines=[signed_line(code, amount, text, branch_id) for code, amount in amounts],
    )


async def post_purchase_return(
    conn, ctx, *, note_id: UUID, credited, text: str, branch_id: UUID | None, created_by: UUID | None = None, vat=0,
) -> None:
    """Goods sent back. They leave at what they cost (oldest first); the supplier credits the order's price.

    `vat` is the part of `credited` that the shop had claimed.
    """
    credited, vat = _stored(credited), _stored(vat)
    cost = await _movement_cost(conn, "purchase_return", note_id)
    amounts = ((PAYABLE, credited), (INPUT_VAT, -vat), (INVENTORY, -cost), (STOCK_LOSS, cost - credited + vat))
    await post(
        conn, ctx, ref_type="purchase_return", ref_id=note_id, entry_date=shop_today(), created_by=created_by,
        lines=[signed_line(code, amount, text, branch_id) for code, amount in amounts],
    )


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
    already. Income is always the total less VAT, so the rounding of the bill is part of it.
    """
    total, vat = _stored(total), _stored(vat)
    cost = await _movement_cost(conn, movements, ref_id)
    sign = -1 if back else 1
    amounts = (
        (RECEIVABLE, total), (VAT_PAYABLE, -vat), (SALES, vat - total),
        (COST_OF_GOODS, cost), (INVENTORY, -cost),
    )
    await post(
        conn, ctx, ref_type=ref_type, ref_id=ref_id, entry_date=entry_date, branch_id=branch_id,
        created_by=created_by, lines=[signed_line(code, sign * amount, text, branch_id) for code, amount in amounts],
    )


async def post_money(
    conn, ctx, *, ref_type: str, ref_id: UUID, method: str, amount, entry_date: date, against: str,
    branch_id: UUID | None, money_branch_id: UUID | None = None, created_by: UUID | None = None,
    refund: bool = False, bank_account_id: UUID | None = None,
) -> None:
    """Money taken, or with `refund` given back. `against` is what it settles: 1100, or 2300 for an advance.

    `branch_id` is the invoice's branch and `money_branch_id` the one whose drawer the money is in,
    when they differ.
    """
    money_branch_id = money_branch_id or branch_id
    account = await money_account_for(conn, ctx, method, bank_account_id)
    amount = -_stored(amount) if refund else _stored(amount)
    text = f"{ref_type.replace('_', ' ').capitalize()} ({method})"
    await post(
        conn, ctx, ref_type=ref_type, ref_id=ref_id, entry_date=entry_date, created_by=created_by,
        lines=[
            signed_line(account, amount, text, money_branch_id),
            signed_line(against, -amount, text, branch_id or money_branch_id),
        ],
    )
