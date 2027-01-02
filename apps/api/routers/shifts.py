"""Cashier shifts, the cash counted at their end, and the day-end report."""
from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID, uuid4

import asyncpg
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from core.clock import sale_time, shop_today
from core.dependencies import MANAGER_ROLES, AccountantDep, BranchDep, StaffDep
from core.tenant_context import TenantCtxDep
from routers.reports import _workbook, _xlsx
from services.ledger import _MONEY_ACCOUNTS, STOCK_LOSS, ZERO, post, signed_line

router = APIRouter(prefix="/v1/tenant/shifts", tags=["shifts"])

# Every other method is money in the drawer, as in services.ledger.money_account. VAT kept back
# from a supplier moves no money.
_NOT_CASH = [*_MONEY_ACCOUNTS, "vat_deducted"]


class ShiftOpen(BaseModel):
    # The client's own id: a till opens a shift offline and sends it later.
    id: UUID | None = None
    opening_cash: Decimal = Field(..., ge=0, max_digits=18, decimal_places=2)
    opened_at: datetime | None = None


class ShiftClose(BaseModel):
    counted_cash: Decimal = Field(..., ge=0, max_digits=18, decimal_places=2)
    note: str | None = Field(default=None, max_length=500)
    closed_at: datetime | None = None


class ShiftCashOut(BaseModel):
    received: Decimal = ZERO
    refunded: Decimal = ZERO
    expenses: Decimal = ZERO
    purchases: Decimal = ZERO
    supplier_payments: Decimal = ZERO
    moved_out: Decimal = ZERO
    moved_in: Decimal = ZERO


class ShiftOut(BaseModel):
    id: UUID
    branch_id: UUID
    branch_name: str | None = None
    staff_id: UUID
    staff_name: str | None = None
    opened_at: datetime
    opening_cash: Decimal
    closed_at: datetime | None
    counted_cash: Decimal | None
    expected_cash: Decimal
    difference: Decimal | None
    note: str | None
    changed_after_close: bool
    late_expected_cash: Decimal | None
    late_difference: Decimal | None
    cash: ShiftCashOut


class CurrentShiftOut(BaseModel):
    shift: ShiftOut | None


class ShiftListOut(BaseModel):
    items: list[ShiftOut]


class DayEndRow(BaseModel):
    branch_id: UUID | None
    branch_name: str | None = None
    staff_id: UUID | None = None
    staff_name: str | None = None
    sales_count: int = 0
    sales: Decimal = ZERO
    returns: Decimal = ZERO
    discount: Decimal = ZERO
    due: Decimal = ZERO
    # Money received less money given back, by payment method.
    methods: dict[str, Decimal] = {}
    expected: Decimal | None = None
    counted: Decimal | None = None
    difference: Decimal | None = None
    open_shifts: int = 0
    changed_after_close: bool = False


class DayEndOut(BaseModel):
    day: date
    cashiers: list[DayEndRow]
    branches: list[DayEndRow]
    total: DayEndRow


_CASH_SQL = """
    SELECT
        (SELECT COALESCE(SUM(amount), 0) FROM tenant_data.invoice_settlements
          WHERE shift_id = $1 AND source NOT IN ('collection', 'advance') AND payment_method <> ALL($2::text[]))
        -- An advance is counted when it is taken, not again when the sale is issued.
        + (SELECT COALESCE(SUM(amount), 0) FROM tenant_data.invoice_advances
          WHERE shift_id = $1 AND payment_method <> ALL($2::text[]))
        -- A collection is counted whole, however it is tied to invoices.
        + (SELECT COALESCE(SUM(amount), 0) FROM tenant_data.customer_collections
          WHERE shift_id = $1 AND payment_method <> ALL($2::text[]))
        -- Cancelled money leaves the drawer of the shift that cancelled it; a closed shift keeps its figures.
        - (SELECT COALESCE(SUM(amount), 0) FROM tenant_data.invoice_settlements
          WHERE void_shift_id = $1 AND source = 'counter' AND payment_method <> ALL($2::text[]))
        - (SELECT COALESCE(SUM(amount), 0) FROM tenant_data.customer_collections
          WHERE void_shift_id = $1 AND payment_method <> ALL($2::text[])) AS received,
        (SELECT COALESCE(SUM(amount), 0) FROM tenant_data.invoice_refunds
          WHERE shift_id = $1 AND payment_method <> ALL($2::text[]))
        + (SELECT COALESCE(SUM(amount), 0) FROM tenant_data.invoice_advances
          WHERE return_shift_id = $1 AND return_method <> ALL($2::text[])) AS refunded,
        (SELECT COALESCE(SUM(amount), 0) FROM tenant_data.expenses
          WHERE shift_id = $1 AND payment_method <> ALL($2::text[]))
        - (SELECT COALESCE(SUM(amount), 0) FROM tenant_data.expenses
          WHERE void_shift_id = $1 AND payment_method <> ALL($2::text[])) AS expenses,
        (SELECT COALESCE(SUM(paid_amount), 0) FROM tenant_data.stock_transactions
          WHERE shift_id = $1 AND paid_by = 'cash')
        - (SELECT COALESCE(SUM(paid_amount), 0) FROM tenant_data.stock_transactions
          WHERE void_shift_id = $1 AND paid_by = 'cash') AS purchases,
        (SELECT COALESCE(SUM(amount), 0) FROM tenant_data.supplier_payments
          WHERE shift_id = $1 AND payment_method <> ALL($2::text[]))
        - (SELECT COALESCE(SUM(amount), 0) FROM tenant_data.supplier_payments
          WHERE void_shift_id = $1 AND payment_method <> ALL($2::text[])) AS supplier_payments,
        (SELECT COALESCE(SUM(t.amount), 0) FROM tenant_data.account_transfers t
          JOIN tenant_data.accounts a ON a.id = t.from_account_id
          WHERE t.shift_id = $1 AND a.code = '1000')
        - (SELECT COALESCE(SUM(t.amount), 0) FROM tenant_data.account_transfers t
          JOIN tenant_data.accounts a ON a.id = t.from_account_id
          WHERE t.void_shift_id = $1 AND a.code = '1000') AS moved_out,
        (SELECT COALESCE(SUM(t.amount), 0) FROM tenant_data.account_transfers t
          JOIN tenant_data.accounts a ON a.id = t.to_account_id
          WHERE t.shift_id = $1 AND a.code = '1000')
        - (SELECT COALESCE(SUM(t.amount), 0) FROM tenant_data.account_transfers t
          JOIN tenant_data.accounts a ON a.id = t.to_account_id
          WHERE t.void_shift_id = $1 AND a.code = '1000') AS moved_in
"""

_SHIFT_SQL = """
    SELECT s.*, b.name AS branch_name, st.full_name AS staff_name
    FROM tenant_data.shifts s
    JOIN tenant_data.branches b ON b.id = s.branch_id
    JOIN tenant_data.staff st ON st.id = s.staff_id
"""


async def _cash(conn, row) -> tuple[ShiftCashOut, Decimal]:
    """What went into and out of the drawer in this shift, and what should be there now."""
    cash = ShiftCashOut(**dict(await conn.fetchrow(_CASH_SQL, row["id"], _NOT_CASH)))
    expected = (
        row["opening_cash"] + cash.received + cash.moved_in - cash.refunded - cash.expenses
        - cash.purchases - cash.supplier_payments - cash.moved_out
    )
    return cash, expected


async def _shift(conn, shift_id: UUID) -> ShiftOut | None:
    row = await conn.fetchrow(_SHIFT_SQL + " WHERE s.id = $1", shift_id)
    return await _out(conn, row) if row else None


async def _out(conn, row) -> ShiftOut:
    cash, expected = await _cash(conn, row)
    data = dict(row)
    data.pop("tenant_id", None)
    data.pop("closed_by", None)
    if row["closed_at"] is not None:
        expected = row["expected_cash"]
    return ShiftOut(**{**data, "expected_cash": expected}, cash=cash)


async def _lock(conn, ctx) -> None:
    """The audit trigger's lock: every money record of the shop waits, so none is half counted."""
    await conn.execute("SELECT pg_advisory_xact_lock(hashtextextended($1::text, 0))", str(ctx.tenant_id))


async def _post_difference(conn, ctx, row, change: Decimal, staff: str) -> None:
    """Cash found (above zero) or missing (below zero), against stock and cash losses."""
    await post(
        conn, ctx, ref_type="shift", ref_id=row["id"], entry_date=shop_today(), branch_id=row["branch_id"],
        created_by=staff,
        lines=[
            signed_line(code, amount, "Cash counted at the end of a shift", row["branch_id"])
            for code, amount in (("1000", change), (STOCK_LOSS, -change))
        ],
    )


async def mark_late(conn, ctx, shift_id: UUID, staff: str) -> None:
    """A sale arrived for this shift. If it is closed, keep its figures and put the new ones beside them."""
    row = await conn.fetchrow("SELECT * FROM tenant_data.shifts WHERE id = $1 FOR NO KEY UPDATE", shift_id)
    if row is None or row["closed_at"] is None:
        return
    _, expected = await _cash(conn, row)
    difference = row["counted_cash"] - expected
    before = row["difference"] if row["late_difference"] is None else row["late_difference"]
    await conn.execute(
        """
        UPDATE tenant_data.shifts
        SET changed_after_close = true, late_expected_cash = $2, late_difference = $3
        WHERE id = $1
        """,
        shift_id, expected, difference,
    )
    await _post_difference(conn, ctx, row, difference - before, staff)


@router.get("/current", response_model=CurrentShiftOut)
async def current_shift(ctx: TenantCtxDep, auth: StaffDep):
    async with ctx.transaction() as conn:
        row = await conn.fetchrow(
            _SHIFT_SQL + " WHERE s.staff_id = $1 AND s.closed_at IS NULL", UUID(str(auth["uid"]))
        )
        return CurrentShiftOut(shift=await _out(conn, row) if row else None)


@router.post("", response_model=ShiftOut)
async def open_shift(ctx: TenantCtxDep, body: ShiftOpen, auth: StaffDep, branch: BranchDep):
    """Opens the caller's shift. Sent again, or while one is open, it returns that shift."""
    staff = UUID(str(auth["uid"]))
    shift_id = body.id or uuid4()
    try:
        async with ctx.transaction() as conn:
            await _lock(conn, ctx)
            found = await conn.fetchval(
                """
                SELECT id FROM tenant_data.shifts
                WHERE staff_id = $1 AND (id = $2 OR closed_at IS NULL)
                ORDER BY (id = $2) DESC LIMIT 1
                """,
                staff, shift_id,
            )
            if found is None:
                await conn.execute(
                    """
                    INSERT INTO tenant_data.shifts (id, tenant_id, branch_id, staff_id, opened_at, opening_cash)
                    VALUES ($1, $2, $3, $4, $5, $6)
                    """,
                    shift_id, ctx.tenant_id, await branch.resolve(conn), staff, sale_time(body.opened_at),
                    body.opening_cash,
                )
            return await _shift(conn, found or shift_id)
    except asyncpg.UniqueViolationError:
        raise HTTPException(status_code=409, detail="This shift id is already used")
    except asyncpg.ForeignKeyViolationError:
        raise HTTPException(status_code=403, detail="Unknown staff member")


@router.post("/{shift_id}/close", response_model=ShiftOut)
async def close_shift(ctx: TenantCtxDep, shift_id: UUID, body: ShiftClose, auth: StaffDep):
    """Counts the drawer. Sent again, it returns the shift as it was closed."""
    async with ctx.transaction() as conn:
        await _lock(conn, ctx)
        row = await conn.fetchrow("SELECT * FROM tenant_data.shifts WHERE id = $1 FOR NO KEY UPDATE", shift_id)
        # Another cashier's shift looks like no shift.
        if row is None or (auth["role"] not in MANAGER_ROLES and str(row["staff_id"]) != str(auth["uid"])):
            raise HTTPException(status_code=404, detail="Shift not found")
        if row["closed_at"] is None:
            _, expected = await _cash(conn, row)
            difference = body.counted_cash - expected
            await conn.execute(
                """
                UPDATE tenant_data.shifts
                SET closed_at = $2, counted_cash = $3, expected_cash = $4, difference = $5, note = $6,
                    closed_by = $7
                WHERE id = $1
                """,
                shift_id, max(sale_time(body.closed_at), row["opened_at"]), body.counted_cash, expected,
                difference, body.note, UUID(str(auth["uid"])),
            )
            await _post_difference(conn, ctx, row, difference, auth["uid"])
        return await _shift(conn, shift_id)


@router.get("", response_model=ShiftListOut)
async def list_shifts(ctx: TenantCtxDep, auth: StaffDep, date_from: date | None = None, date_to: date | None = None):
    """The latest 100 shifts. A cashier sees their own."""
    own = UUID(str(auth["uid"])) if auth["role"] == "cashier" else None
    async with ctx.transaction() as conn:
        rows = await conn.fetch(
            _SHIFT_SQL + """
            WHERE ($1::uuid IS NULL OR s.staff_id = $1)
              AND ($2::date IS NULL OR s.opened_at >= $2::date)
              AND ($3::date IS NULL OR s.opened_at < $3::date + 1)
            ORDER BY s.opened_at DESC LIMIT 100
            """,
            own, date_from, date_to,
        )
        return ShiftListOut(items=[await _out(conn, row) for row in rows])


# (branch, cashier, what, payment method, amount). $1 is the day. A sale counts on its own day, money on
# the day it changed hands, a return on the day of its note. Online payments have no cashier.
_DAY_SQL = """
    WITH noted AS (
        SELECT invoice_id, SUM(total_adjustment) AS returned FROM tenant_data.credit_notes GROUP BY invoice_id
    ),
    sold AS (
        SELECT i.branch_id, i.created_by AS staff_id, i.total_amount + COALESCE(n.returned, 0) AS total,
               i.discount, i.balance_due
        FROM tenant_data.invoices i LEFT JOIN noted n ON n.invoice_id = i.id
        WHERE i.status NOT IN ('draft', 'cancelled') AND NOT i.is_opening
          AND i.created_at >= $1::date AND i.created_at < $1::date + 1
    ),
    money AS (
        SELECT COALESCE(h.branch_id, i.branch_id) AS branch_id,
               COALESCE(h.staff_id, s.received_by, i.created_by) AS staff_id, s.payment_method, s.amount,
               CASE WHEN s.source = 'counter' THEN s.created_at ELSE i.created_at END AS at
        FROM tenant_data.invoice_settlements s
        JOIN tenant_data.invoices i ON i.id = s.invoice_id
        LEFT JOIN tenant_data.shifts h ON h.id = s.shift_id
        WHERE s.source NOT IN ('collection', 'advance') AND s.status = 'completed' AND i.status <> 'cancelled'
        UNION ALL
        SELECT a.branch_id, a.received_by, a.payment_method, a.amount, a.created_at
        FROM tenant_data.invoice_advances a
        UNION ALL
        SELECT a.branch_id, a.returned_by, a.return_method, -a.amount, a.returned_at
        FROM tenant_data.invoice_advances a WHERE a.status = 'returned'
        UNION ALL
        SELECT COALESCE(h.branch_id, t.branch_id), COALESCE(h.staff_id, t.received_by), c.payment_method,
               c.amount, c.collection_date::timestamptz
        FROM tenant_data.customer_collections c
        LEFT JOIN tenant_data.shifts h ON h.id = c.shift_id
        LEFT JOIN LATERAL (
            SELECT i.branch_id, s.received_by FROM tenant_data.invoice_settlements s
            JOIN tenant_data.invoices i ON i.id = s.invoice_id
            WHERE s.collection_id = c.id LIMIT 1
        ) t ON true
        WHERE c.voided_at IS NULL
        UNION ALL
        SELECT i.branch_id, NULL, p.gateway, p.amount, p.created_at
        FROM tenant_data.payments p LEFT JOIN tenant_data.invoices i ON i.id = p.invoice_id
        WHERE p.status = 'completed' AND i.status IS DISTINCT FROM 'cancelled'
        UNION ALL
        SELECT COALESCE(h.branch_id, i.branch_id), COALESCE(h.staff_id, r.created_by), r.payment_method,
               -r.amount, r.created_at
        FROM tenant_data.invoice_refunds r
        JOIN tenant_data.invoices i ON i.id = r.invoice_id
        LEFT JOIN tenant_data.shifts h ON h.id = r.shift_id
        UNION ALL
        SELECT i.branch_id, NULL, p.gateway, -r.amount, r.created_at
        FROM tenant_data.payment_refunds r
        JOIN tenant_data.payments p ON p.id = r.payment_id
        LEFT JOIN tenant_data.invoices i ON i.id = p.invoice_id
        WHERE p.status = 'completed' AND i.status IS DISTINCT FROM 'cancelled'
    )
    SELECT branch_id, staff_id, 'sales' AS what, NULL::text AS method, total AS amount FROM sold
    UNION ALL SELECT branch_id, staff_id, 'discount', NULL, discount FROM sold
    UNION ALL SELECT branch_id, staff_id, 'due', NULL, balance_due FROM sold
    UNION ALL
    SELECT i.branch_id, COALESCE(h.staff_id, i.created_by), 'returns', NULL, c.total_adjustment
    FROM tenant_data.credit_notes c
    JOIN tenant_data.invoices i ON i.id = c.invoice_id
    LEFT JOIN tenant_data.shifts h ON h.id = c.shift_id
    WHERE c.created_at >= $1::date AND c.created_at < $1::date + 1
    UNION ALL
    SELECT branch_id, staff_id, 'money', payment_method, amount FROM money
    WHERE at >= $1::date AND at < $1::date + 1
"""


def _add(row: DayEndRow, other: DayEndRow) -> None:
    for name in ("sales_count", "sales", "returns", "discount", "due", "open_shifts"):
        setattr(row, name, getattr(row, name) + getattr(other, name))
    for method, amount in other.methods.items():
        row.methods[method] = row.methods.get(method, ZERO) + amount
    for name in ("expected", "counted", "difference"):
        value = getattr(other, name)
        if value is not None:
            setattr(row, name, (getattr(row, name) or ZERO) + value)
    row.changed_after_close = row.changed_after_close or other.changed_after_close


async def _day_end(conn, day: date) -> DayEndOut:
    rows: dict[tuple, DayEndRow] = {}

    def row_of(branch_id, staff_id) -> DayEndRow:
        return rows.setdefault((branch_id, staff_id), DayEndRow(branch_id=branch_id, staff_id=staff_id, methods={}))

    for part in await conn.fetch(_DAY_SQL, day):
        row, what = row_of(part["branch_id"], part["staff_id"]), part["what"]
        if what == "money":
            row.methods[part["method"]] = row.methods.get(part["method"], ZERO) + part["amount"]
        else:
            setattr(row, what, getattr(row, what) + part["amount"])
            if what == "sales":
                row.sales_count += 1

    # A shift belongs to the day it was closed, or opened while it is still open.
    shifts = await conn.fetch(
        "SELECT * FROM tenant_data.shifts WHERE COALESCE(closed_at, opened_at) >= $1::date "
        "AND COALESCE(closed_at, opened_at) < $1::date + 1",
        day,
    )
    for shift in shifts:
        part = DayEndRow(branch_id=shift["branch_id"], changed_after_close=shift["changed_after_close"])
        if shift["closed_at"] is None:
            part.open_shifts = 1
            _, part.expected = await _cash(conn, shift)
        else:
            late = shift["late_difference"] is not None
            part.expected = shift["late_expected_cash" if late else "expected_cash"]
            part.counted = shift["counted_cash"]
            part.difference = shift["late_difference" if late else "difference"]
        _add(row_of(shift["branch_id"], shift["staff_id"]), part)

    branch_names = {r["id"]: r["name"] for r in await conn.fetch("SELECT id, name FROM tenant_data.branches")}
    staff_names = {r["id"]: r["full_name"] for r in await conn.fetch("SELECT id, full_name FROM tenant_data.staff")}
    branches: dict[UUID | None, DayEndRow] = {}
    total = DayEndRow(branch_id=None, methods={})
    for row in rows.values():
        row.branch_name = branch_names.get(row.branch_id)
        row.staff_name = staff_names.get(row.staff_id)
        branch = branches.setdefault(
            row.branch_id, DayEndRow(branch_id=row.branch_id, branch_name=row.branch_name, methods={})
        )
        _add(branch, row)
        _add(total, row)
    order = lambda r: (r.branch_name or "", r.staff_name or "")  # noqa: E731
    return DayEndOut(
        day=day, cashiers=sorted(rows.values(), key=order), branches=sorted(branches.values(), key=order),
        total=total,
    )


def _sheet(report: DayEndOut):
    methods = sorted(report.total.methods)
    headers = ["Branch", "Cashier", "Sales", "Sales amount", "Returns", "Discount", "Due",
               *methods, "Expected cash", "Counted cash", "Difference"]

    def line(row: DayEndRow, branch: str, name: str) -> list:
        return [branch, name, row.sales_count, row.sales, row.returns, row.discount, row.due,
                *(row.methods.get(method, ZERO) for method in methods), row.expected, row.counted, row.difference]

    rows = [line(r, r.branch_name or "-", r.staff_name or "-") for r in report.cashiers]
    rows += [line(r, r.branch_name or "-", "All cashiers") for r in report.branches]
    rows.append(line(report.total, "All branches", ""))
    return _workbook("Day end", headers, rows)


@router.get("/day-end", response_model=DayEndOut)
async def day_end(ctx: TenantCtxDep, _auth: AccountantDep, day: date | None = None,
                  format: Literal["json", "xlsx"] = "json"):
    day = day or shop_today()
    async with ctx.transaction() as conn:
        report = await _day_end(conn, day)
    if format == "xlsx":
        return _xlsx(await run_in_threadpool(_sheet, report), f"day_end_{day}.xlsx")
    return report
