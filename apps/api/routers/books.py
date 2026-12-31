"""The books: trial balance, profit and loss, balance sheet and the cash book.

All of it is read from ledger_entries by entry_date, so a late till sale counts on the day it was made.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query

from core.dependencies import AccountantDep
from core.tenant_context import TenantCtxDep
from routers.reports import MAX_REPORT_DAYS, _check_range
from schemas import BalanceSheetOut, LedgerViewOut, ProfitLossOut, TrialBalanceOut
from schemas.report import LedgerLineOut, TrialBalanceTotals
from services.report_files import FileFormat, Lang, report_file
from services.ledger import COST_OF_GOODS, EXPENSES, SALES, STOCK_LOSS, ZERO

router = APIRouter(prefix="/v1/tenant/books", tags=["books"])

# $1 and $2 are the first and the last day, $3 the branch or null for the whole shop. Lines from before
# 049 have no branch; the main branch took them over when 051 opened the books.
_LINES = """
    FROM tenant_data.ledger_entries l
    WHERE l.entry_date <= $2 AND ($3::uuid IS NULL OR COALESCE(
        l.branch_id, (SELECT id FROM tenant_data.branches WHERE is_main)) = $3)
"""

_ACCOUNTS_SQL = f"""
    SELECT a.code, a.name_en, a.name_bn, a.account_type::text AS account_type, s.opening, s.debit, s.credit
    FROM tenant_data.accounts a
    JOIN (
        SELECT l.account_code,
               COALESCE(SUM(COALESCE(l.debit, 0) - COALESCE(l.credit, 0)) FILTER (WHERE l.entry_date < $1), 0) AS opening,
               COALESCE(SUM(l.debit) FILTER (WHERE l.entry_date >= $1), 0) AS debit,
               COALESCE(SUM(l.credit) FILTER (WHERE l.entry_date >= $1), 0) AS credit
        {_LINES}
        GROUP BY l.account_code
    ) s ON s.account_code = a.code
    ORDER BY a.code
"""

# A line whose expense is gone, or that never had one, has no category.
_EXPENSES_SQL = f"""
    SELECT c.id AS category_id, c.name_en, c.name_bn, SUM(s.amount) AS amount
    FROM (
        SELECT CASE WHEN l.reference_type = 'expense' THEN l.reference_id END AS expense_id,
               COALESCE(l.debit, 0) - COALESCE(l.credit, 0) AS amount
        {_LINES} AND l.entry_date >= $1 AND l.account_code = '{EXPENSES}'
    ) s
    LEFT JOIN tenant_data.expenses e ON e.id = s.expense_id
    LEFT JOIN tenant_data.expense_categories c ON c.id = e.category_id
    GROUP BY c.id
    ORDER BY c.id IS NULL, amount DESC, c.name_en
"""

# The paper a line `p` was posted from, and who it was with: at most one of these finds anything.
_PAPER_SQL = """
    SELECT i.invoice_no AS document_no, c.name_en AS party
    FROM tenant_data.invoices i
    LEFT JOIN tenant_data.customers c ON c.id = i.customer_id
    WHERE i.id = CASE p.reference_type
        WHEN 'sale' THEN p.reference_id
        WHEN 'sale_cancel' THEN p.reference_id
        WHEN 'payment' THEN (SELECT invoice_id FROM tenant_data.invoice_settlements WHERE id = p.reference_id)
        WHEN 'advance' THEN (SELECT invoice_id FROM tenant_data.invoice_advances WHERE id = p.reference_id)
        WHEN 'advance_vat' THEN (SELECT invoice_id FROM tenant_data.invoice_advances WHERE id = p.reference_id)
        WHEN 'advance_used' THEN (SELECT invoice_id FROM tenant_data.invoice_advances WHERE id = p.reference_id)
        WHEN 'advance_return' THEN (SELECT invoice_id FROM tenant_data.invoice_advances WHERE id = p.reference_id)
        WHEN 'advance_return_vat' THEN (SELECT invoice_id FROM tenant_data.invoice_advances WHERE id = p.reference_id)
        WHEN 'refund' THEN (SELECT invoice_id FROM tenant_data.invoice_refunds WHERE id = p.reference_id)
        WHEN 'credit_note' THEN (SELECT invoice_id FROM tenant_data.credit_notes WHERE id = p.reference_id)
        WHEN 'gateway_payment' THEN (SELECT invoice_id FROM tenant_data.payments WHERE id = p.reference_id)
        WHEN 'gateway_refund' THEN (
            SELECT g.invoice_id FROM tenant_data.payment_refunds r
            JOIN tenant_data.payments g ON g.id = r.payment_id WHERE r.id = p.reference_id)
    END
    UNION ALL
    SELECT (SELECT string_agg(i.invoice_no, ', ' ORDER BY i.invoice_no)
            FROM tenant_data.invoice_settlements s JOIN tenant_data.invoices i ON i.id = s.invoice_id
            WHERE s.collection_id = cc.id), c.name_en
    FROM tenant_data.customer_collections cc
    JOIN tenant_data.customers c ON c.id = cc.customer_id
    WHERE p.reference_type = 'collection' AND cc.id = p.reference_id
    UNION ALL
    SELECT m.document_no, u.name_en
    FROM (
        SELECT po_no AS document_no, supplier_id FROM tenant_data.purchase_orders
        WHERE p.reference_type = 'purchase' AND id = p.reference_id
        UNION ALL
        SELECT payment_no, supplier_id FROM tenant_data.supplier_payments
        WHERE p.reference_type = 'supplier_payment' AND id = p.reference_id
        UNION ALL
        SELECT note_no, supplier_id FROM tenant_data.debit_notes
        WHERE p.reference_type = 'purchase_return' AND id = p.reference_id
    ) m
    LEFT JOIN tenant_data.suppliers u ON u.id = m.supplier_id
"""

# One statement, so a sale posted meanwhile cannot make the totals and the lines differ.
_LEDGER_SQL = f"""
    WITH moves AS (
        SELECT l.id, l.created_at, l.entry_date, l.reference_type, l.reference_id, l.description,
               COALESCE(l.debit, 0) AS debit, COALESCE(l.credit, 0) AS credit
        {_LINES} AND l.account_code = $4
    ),
    totals AS (
        SELECT COALESCE(SUM(debit - credit) FILTER (WHERE entry_date < $1), 0) AS opening,
               COALESCE(SUM(debit) FILTER (WHERE entry_date >= $1), 0) AS total_debit,
               COALESCE(SUM(credit) FILTER (WHERE entry_date >= $1), 0) AS total_credit,
               COUNT(*) FILTER (WHERE entry_date >= $1) AS line_count
        FROM moves
    ),
    page AS (
        SELECT *, SUM(debit - credit) OVER (ORDER BY entry_date, created_at, id) AS moved
        FROM moves
        WHERE entry_date >= $1
        ORDER BY entry_date, created_at, id
        LIMIT $5 OFFSET $6
    )
    SELECT t.*, p.*, t.opening + p.moved AS balance, d.document_no, d.party
    FROM totals t LEFT JOIN page p ON true
    LEFT JOIN LATERAL ({_PAPER_SQL}) d ON true
    ORDER BY p.entry_date, p.created_at, p.id
"""


class _Period:
    """The dates and the branch that every report takes."""

    def __init__(self, date_from: date, date_to: date, branch_id: UUID | None = None):
        _check_range(date_from, date_to)
        self.dates = {"date_from": date_from, "date_to": date_to}
        self.args = (date_from, date_to, branch_id)

    async def check_branch(self, conn) -> None:
        # A closed branch still has its history.
        branch_id = self.args[2]
        if branch_id and not await conn.fetchval("SELECT 1 FROM tenant_data.branches WHERE id = $1", branch_id):
            raise HTTPException(status_code=404, detail="Branch not found")

    async def file(self, ctx, auth, fmt, lang, title: str, headers: list[str], rows: list[list], slug: str = ""):
        start, end = self.dates.values()
        return await report_file(
            ctx, auth, fmt, lang, title=title, name=f"{slug or title.lower().replace(' ', '_')}_{start}_to_{end}",
            headers=headers, rows=rows, period=(start, end),
        )


PeriodDep = Annotated[_Period, Depends()]


async def _accounts(ctx, period: _Period) -> list[dict]:
    """The accounts with any line until the last day. Amounts are debit less credit."""
    async with ctx.transaction() as conn:
        await period.check_branch(conn)
        rows = await conn.fetch(_ACCOUNTS_SQL, *period.args)
    return [dict(row) | {"closing": row["opening"] + row["debit"] - row["credit"]} for row in rows]


@router.get("/trial-balance", response_model=TrialBalanceOut)
async def trial_balance(
    ctx: TenantCtxDep, auth: AccountantDep, period: PeriodDep, format: FileFormat = "json",
    lang: Lang = "en",
):
    """Every account: what it held before, what moved, and what it holds as a debit or a credit."""
    accounts = [
        row | {"closing_debit": max(row["closing"], ZERO), "closing_credit": max(-row["closing"], ZERO)}
        for row in await _accounts(ctx, period)
    ]
    totals = {key: sum((row[key] for row in accounts), ZERO) for key in TrialBalanceTotals.model_fields}
    if format != "json":
        return await period.file(
            ctx, auth, format, lang, "Trial balance",
            ["Code", "Account", "Opening (debit less credit)", "Debit", "Credit", "Closing debit", "Closing credit"],
            [[row["code"], row["name_en"], *(row[key] for key in totals)] for row in accounts]
            + [["", "Total", *totals.values()]],
        )
    return TrialBalanceOut(**period.dates, accounts=accounts, totals=totals)


@router.get("/profit-loss", response_model=ProfitLossOut)
async def profit_loss(
    ctx: TenantCtxDep, auth: AccountantDep, period: PeriodDep, format: FileFormat = "json",
    lang: Lang = "en",
):
    """Sales less the cost of the goods, the expenses by category and the lost stock."""
    async with ctx.transaction() as conn:
        await period.check_branch(conn)
        rows = await conn.fetch(_ACCOUNTS_SQL, *period.args)
        expenses = [dict(row) for row in await conn.fetch(_EXPENSES_SQL, *period.args)]
    moved = {row["code"]: row["debit"] - row["credit"] for row in rows}
    sales, cost, lost = -moved.get(SALES, ZERO), moved.get(COST_OF_GOODS, ZERO), moved.get(STOCK_LOSS, ZERO)
    spent = sum((row["amount"] for row in expenses), ZERO)
    report = ProfitLossOut(
        **period.dates, sales=sales, cost_of_goods=cost, gross_profit=sales - cost, expenses=expenses,
        expenses_total=spent, stock_loss=lost, net_profit=sales - cost - spent - lost,
    )
    if format != "json":
        return await period.file(ctx, auth, format, lang, "Profit and loss", ["Item", "Amount"], [
            ["Sales, without VAT", sales],
            ["Cost of goods sold", -cost],
            ["Gross profit", report.gross_profit],
            *([row["name_en"] or "Other expenses", -row["amount"]] for row in expenses),
            ["Stock loss and gain", -lost],
            ["Net profit", report.net_profit],
        ], slug="profit_loss")
    return report


@router.get("/balance-sheet", response_model=BalanceSheetOut)
async def balance_sheet(
    ctx: TenantCtxDep, auth: AccountantDep, period: PeriodDep, format: FileFormat = "json",
    lang: Lang = "en",
):
    """What the shop has and owes at the end of the last day, with the profit of the dates under equity."""
    accounts = await _accounts(ctx, period)

    def side(kind: str, sign: int) -> list[dict]:
        return [
            row | {"amount": sign * row["closing"]}
            for row in accounts if row["account_type"] == kind and row["closing"]
        ]

    # Income is a credit, so it is below zero here.
    results = [row for row in accounts if row["account_type"] in ("revenue", "expense")]
    earlier = -sum((row["opening"] for row in results), ZERO)
    period_profit = -sum((row["debit"] - row["credit"] for row in results), ZERO)
    assets, liabilities, equity = side("asset", 1), side("liability", -1), side("equity", -1)

    def total(rows: list[dict]) -> Decimal:
        return sum((row["amount"] for row in rows), ZERO)

    report = BalanceSheetOut(
        **period.dates, assets=assets, liabilities=liabilities, equity=equity, earlier_profit=earlier,
        period_profit=period_profit, total_assets=total(assets), total_liabilities=total(liabilities),
        total_equity=total(equity) + earlier + period_profit,
    )
    if format != "json":
        def lines(rows: list[dict]) -> list[list]:
            return [[row["name_en"], row["amount"]] for row in rows]

        return await period.file(ctx, auth, format, lang, "Balance sheet", ["Item", "Amount"], [
            *lines(assets), ["Total assets", report.total_assets],
            *lines(liabilities), ["Total liabilities", report.total_liabilities],
            *lines(equity), ["Profit of earlier periods", earlier], ["Profit of these dates", period_profit],
            ["Total equity", report.total_equity],
            ["Total liabilities and equity", report.total_liabilities + report.total_equity],
        ])
    return report


@router.get("/ledger", response_model=LedgerViewOut)
async def ledger_view(
    ctx: TenantCtxDep, auth: AccountantDep, period: PeriodDep,
    account: str = Query("1000", max_length=20, description="Left out, it is cash: the cash book"),
    limit: int = Query(100, ge=1, le=500), offset: int = Query(0, ge=0),
    format: FileFormat = "json", lang: Lang = "en",
):
    """One account line by line, with the balance after each. The file has every line, not one page."""
    start, end = period.dates.values()
    if (end - start).days >= MAX_REPORT_DAYS:
        raise HTTPException(status_code=422, detail=f"Choose at most {MAX_REPORT_DAYS} days")
    page = (None, 0) if format != "json" else (limit, offset)
    async with ctx.transaction() as conn:
        await period.check_branch(conn)
        named = await conn.fetchrow("SELECT name_en, name_bn FROM tenant_data.accounts WHERE code = $1", account)
        if named is None:
            raise HTTPException(status_code=404, detail="Account not found")
        rows = await conn.fetch(_LEDGER_SQL, *period.args, account, *page)
    # There is always one row, for the totals; without lines its other columns are empty.
    totals, lines = rows[0], [row for row in rows if row["id"]]
    opening, debit, credit = totals["opening"], totals["total_debit"], totals["total_credit"]
    closing = opening + debit - credit
    if format != "json":
        columns = ("entry_date", "reference_type", "description", "document_no", "party", "debit", "credit", "balance")
        return await period.file(
            ctx, auth, format, lang, "Ledger",
            ["Date", "Type", "Description", "Number", "Party", "In", "Out", "Balance"],
            [
                [start, "", "Opening balance", None, None, None, None, opening],
                *([row[key] for key in columns] for row in lines),
                [end, "", "Closing balance", None, None, debit, credit, closing],
            ],
            slug=f"ledger_{account}",
        )
    return LedgerViewOut(
        **period.dates, account_code=account, **dict(named), opening=opening, debit=debit, credit=credit,
        closing=closing, line_count=totals["line_count"], lines=[LedgerLineOut(**dict(row)) for row in lines],
    )
