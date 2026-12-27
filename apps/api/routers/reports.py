from __future__ import annotations
import calendar
from collections import Counter
from datetime import date
from decimal import Decimal
from typing import Literal
from uuid import UUID
import asyncpg
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import StreamingResponse
import io
import openpyxl
from starlette.concurrency import run_in_threadpool
from schemas import (
    InventoryAgingItem, InventoryAgingReportOut, 
    StockValuationItem, StockValuationReportOut,
    VatRegisterLineOut, VatRegisterReportOut,
    BusinessAnalyticsOut, MethodMoneyOut, SalesSummaryOut,
    SalesByDayOut, SalesTotalsOut, SalesBreakdownOut, DueAgesOut
)
from core.clock import shop_today
from services.sales_report import BUCKETS, daily_income, due_ages, sales_by
from core.tax_numbers import HIGH_VALUE
from core.tenant_context import TenantCtxDep
from core.dependencies import AccountantDep

router = APIRouter(prefix="/v1/tenant/reports", tags=["reports"])

# What the summary and the report by day are both made of, so they cannot differ. $1 and $2 are the
# first and the last day, $3 a branch or null.
# Drafts, cancelled invoices and opening dues are not sales. A return lowers its invoice's total but not its VAT, so
# what was sold is the total plus the credit notes.
_EVENTS_SQL = """
    WITH sold AS (
        SELECT i.created_at::date AS day, i.total_amount + COALESCE(c.returned, 0) AS total,
               i.total_vat AS vat, i.balance_due AS due, i.over_credit_limit, i.review_flags
        FROM tenant_data.invoices i
        LEFT JOIN (
            SELECT invoice_id, SUM(total_adjustment) AS returned
            FROM tenant_data.credit_notes GROUP BY invoice_id
        ) c ON c.invoice_id = i.id
        WHERE i.status NOT IN ('draft', 'cancelled') AND NOT i.is_opening
          AND i.created_at >= $1::date AND i.created_at < $2::date + 1
          AND ($3::uuid IS NULL OR COALESCE(i.branch_id, (SELECT id FROM tenant_data.branches WHERE is_main)) = $3)
    ),
    given_back AS (
        SELECT n.created_at::date AS day, n.total_adjustment AS total, n.adjustment_amount_vat AS vat
        FROM tenant_data.credit_notes n
        LEFT JOIN tenant_data.invoices i ON i.id = n.invoice_id
        WHERE n.created_at >= $1::date AND n.created_at < $2::date + 1
          AND ($3::uuid IS NULL OR COALESCE(i.branch_id, (SELECT id FROM tenant_data.branches WHERE is_main)) = $3)
    ),
    -- Money on the day it changed hands. A till sale may arrive days later, so its payment takes the
    -- sale's date. A collection counts by its own date and not again when it is tied to an invoice.
    all_money AS (
        SELECT s.payment_method, s.amount AS received, 0 AS refunded,
               CASE WHEN s.source = 'counter' THEN s.created_at ELSE i.created_at END AS at, i.branch_id
        FROM tenant_data.invoice_settlements s
        JOIN tenant_data.invoices i ON i.id = s.invoice_id
        WHERE s.source <> 'collection' AND s.status = 'completed' AND i.status <> 'cancelled'
        UNION ALL
        -- A collection has no branch of its own: its journal has.
        SELECT payment_method, amount, 0, collection_date::timestamptz,
               (SELECT l.branch_id FROM tenant_data.ledger_entries l
                WHERE l.reference_type = 'collection' AND l.reference_id = c.id LIMIT 1)
        FROM tenant_data.customer_collections c
        UNION ALL
        SELECT p.gateway, p.amount, 0, p.created_at, i.branch_id
        FROM tenant_data.payments p
        LEFT JOIN tenant_data.invoices i ON i.id = p.invoice_id
        WHERE p.status = 'completed' AND i.status IS DISTINCT FROM 'cancelled'
        UNION ALL
        SELECT f.payment_method, 0, f.amount, f.created_at, i.branch_id
        FROM tenant_data.invoice_refunds f
        LEFT JOIN tenant_data.invoices i ON i.id = f.invoice_id
        UNION ALL
        SELECT p.gateway, 0, r.amount, r.created_at, i.branch_id
        FROM tenant_data.payment_refunds r
        JOIN tenant_data.payments p ON p.id = r.payment_id
        LEFT JOIN tenant_data.invoices i ON i.id = p.invoice_id
        WHERE p.status = 'completed' AND i.status IS DISTINCT FROM 'cancelled'
    ),
    money AS (
        SELECT at::date AS day, payment_method, received, refunded
        FROM all_money
        WHERE at >= $1::date AND at < $2::date + 1
          AND ($3::uuid IS NULL OR COALESCE(branch_id, (SELECT id FROM tenant_data.branches WHERE is_main)) = $3)
    )
"""

_SALES_SQL = _EVENTS_SQL + """
    SELECT s.*, r.*,
           (SELECT COALESCE(SUM(quantity_remaining * unit_cost), 0) FROM tenant_data.cost_layers) AS stock_value
    FROM (
        SELECT COUNT(*) AS sales_count, COALESCE(SUM(total), 0) AS sales_total, COALESCE(SUM(due), 0) AS due_created,
               COUNT(*) FILTER (WHERE over_credit_limit) AS over_limit_count,
               COUNT(*) FILTER (WHERE review_flags IS NOT NULL) AS review_count
        FROM sold
    ) s,
    (SELECT COUNT(*) AS returns_count, COALESCE(SUM(total), 0) AS returns_total FROM given_back) r
"""

_MONEY_SQL = _EVENTS_SQL + """
    SELECT payment_method, SUM(received) AS received, SUM(refunded) AS refunded
    FROM money
    GROUP BY payment_method
    ORDER BY payment_method
"""

_BY_DAY_SQL = _EVENTS_SQL + """
    SELECT $1::date + n AS day,
           COALESCE(s.count, 0) AS sales_count,
           COALESCE(s.total, 0) AS sales_total,
           COALESCE(r.total, 0) AS returns_total,
           COALESCE(s.total, 0) - COALESCE(r.total, 0) AS net_total,
           COALESCE(s.vat, 0) - COALESCE(r.vat, 0) AS vat_total,
           COALESCE(m.received, 0) AS received,
           COALESCE(m.refunded, 0) AS refunded,
           COALESCE(s.due, 0) AS due_created
    FROM generate_series(0, $2::date - $1::date) n
    LEFT JOIN (
        SELECT day, COUNT(*) AS count, SUM(total) AS total, SUM(vat) AS vat, SUM(due) AS due FROM sold GROUP BY day
    ) s ON s.day = $1::date + n
    LEFT JOIN (SELECT day, SUM(total) AS total, SUM(vat) AS vat FROM given_back GROUP BY day) r
        ON r.day = $1::date + n
    LEFT JOIN (SELECT day, SUM(received) AS received, SUM(refunded) AS refunded FROM money GROUP BY day) m
        ON m.day = $1::date + n
    ORDER BY n
"""

MAX_REPORT_DAYS = 366


def _check_range(date_from: date, date_to: date) -> None:
    if date_to < date_from:
        raise HTTPException(status_code=422, detail="date_to is before date_from")


def _check_days(date_from: date, date_to: date) -> None:
    _check_range(date_from, date_to)
    if (date_to - date_from).days >= MAX_REPORT_DAYS:
        raise HTTPException(status_code=422, detail=f"Choose at most {MAX_REPORT_DAYS} days")


async def _check_branch(conn, branch_id: UUID | None) -> None:
    # A closed branch still has its history.
    if branch_id and not await conn.fetchval("SELECT 1 FROM tenant_data.branches WHERE id = $1", branch_id):
        raise HTTPException(status_code=404, detail="Branch not found")


@router.get("/summary", response_model=SalesSummaryOut)
async def sales_summary(ctx: TenantCtxDep, _auth: AccountantDep, date_from: date, date_to: date):
    """Sales, returns and money of a range of days, and the stock held now."""
    _check_range(date_from, date_to)
    async with ctx.transaction() as conn:
        totals = await conn.fetchrow(_SALES_SQL, date_from, date_to, None)
        money = await conn.fetch(_MONEY_SQL, date_from, date_to, None)
    return SalesSummaryOut(
        date_from=date_from, date_to=date_to, **dict(totals),
        collected=[MethodMoneyOut(**dict(row)) for row in money],
    )


@router.get("/sales-by-day", response_model=SalesByDayOut)
async def sales_by_day(
    ctx: TenantCtxDep, _auth: AccountantDep, date_from: date, date_to: date,
    branch_id: UUID | None = None, format: Literal["json", "xlsx"] = "json",
):
    """One row for each day, days without sales included, and the totals. The totals equal /summary.

    Net sales, cost and profit are those of the books.
    """
    _check_days(date_from, date_to)
    async with ctx.transaction() as conn:
        await _check_branch(conn, branch_id)
        rows = [dict(row) for row in await conn.fetch(_BY_DAY_SQL, date_from, date_to, branch_id)]
        income = await daily_income(conn, date_from, date_to, branch_id)
    for row in rows:
        row["net_sales"], row["cost"] = income[row["day"]]
        row["profit"] = row["net_sales"] - row["cost"]
    totals = {key: sum(row[key] for row in rows) for key in SalesTotalsOut.model_fields}
    if format == "xlsx":
        lines = [[row["day"], *(row[key] for key in totals)] for row in rows]
        output = await run_in_threadpool(
            _workbook, "Sales by day",
            ["Date", "Sales", "Sold", "Returned", "Net", "VAT", "Received", "Refunded", "Still due",
             "Net sales", "Cost", "Profit"],
            [*lines, ["Total", *totals.values()]],
        )
        return _xlsx(output, f"sales_by_day_{date_from}_to_{date_to}.xlsx")
    return SalesByDayOut(date_from=date_from, date_to=date_to, days=rows, totals=totals)


@router.get("/sales", response_model=SalesBreakdownOut)
async def sales_breakdown(
    ctx: TenantCtxDep, _auth: AccountantDep, date_from: date, date_to: date,
    by: Literal["product", "category", "brand", "cashier", "salesperson", "branch", "method"],
    branch_id: UUID | None = None, format: Literal["json", "xlsx"] = "json",
):
    """Sales of a range of days in groups. Net sales adds up to sales income in the books."""
    _check_days(date_from, date_to)
    async with ctx.transaction() as conn:
        await _check_branch(conn, branch_id)
        rows, totals = await sales_by(conn, by, date_from, date_to, branch_id)
    if format == "xlsx":
        columns = ("quantity", "net_sales", "vat", "cost", "profit", "returns")
        lines = [[row["name"] or "-", *(row[key] for key in columns)] for row in rows]
        output = await run_in_threadpool(
            _workbook, f"Sales by {by}", [by.title(), "Quantity", "Net sales", "VAT", "Cost", "Profit", "Returns"],
            [*lines, ["Total", *(totals[key] for key in columns)]],
        )
        return _xlsx(output, f"sales_by_{by}_{date_from}_to_{date_to}.xlsx")
    return SalesBreakdownOut(by=by, date_from=date_from, date_to=date_to, rows=rows, totals=totals)


@router.get("/due-ages", response_model=DueAgesOut)
async def due_ages_report(
    ctx: TenantCtxDep, _auth: AccountantDep, branch_id: UUID | None = None,
    format: Literal["json", "xlsx"] = "json",
):
    """What customers owe today, by the age of the invoices."""
    today = shop_today()
    async with ctx.transaction() as conn:
        await _check_branch(conn, branch_id)
        rows, totals = await due_ages(conn, today, branch_id)
    if format == "xlsx":
        columns = (*BUCKETS, "total")
        lines = [[row["name"], row["phone"], *(row[key] for key in columns)] for row in rows]
        output = await run_in_threadpool(
            _workbook, "Dues by age",
            ["Customer", "Phone", "0-30 days", "31-60 days", "61-90 days", "Over 90 days", "Total"],
            [*lines, ["Total", "", *(totals[key] for key in columns)]],
        )
        return _xlsx(output, f"dues_by_age_{today}.xlsx")
    return DueAgesOut(as_of=today, rows=rows, totals=totals)


@router.get("/inventory-aging", response_model=InventoryAgingReportOut)
async def inventory_aging_report(ctx: TenantCtxDep, _auth: AccountantDep, as_of: date | None = None):
    as_of_d = as_of or shop_today()

    async with ctx.transaction() as conn:
        rows = await conn.fetch(
            """
            WITH last_stock AS (
                SELECT product_id, MAX(created_at)::date AS d
                FROM tenant_data.stock_transactions
                GROUP BY product_id
            )
            SELECT p.sku, p.name_en, p.name_bn, p.unit, p.sell_price,
                COALESCE(ls.d, p.created_at::date) AS reference_date,
                GREATEST(0, ($1::date - COALESCE(ls.d, p.created_at::date)))::int AS days_idle,
                CASE
                    WHEN GREATEST(0, ($1::date - COALESCE(ls.d, p.created_at::date))) <= 30 THEN '0_30'
                    WHEN GREATEST(0, ($1::date - COALESCE(ls.d, p.created_at::date))) <= 60 THEN '31_60'
                    WHEN GREATEST(0, ($1::date - COALESCE(ls.d, p.created_at::date))) <= 90 THEN '61_90'
                    ELSE '90_plus'
                END AS bucket
            FROM tenant_data.products p
            LEFT JOIN last_stock ls ON ls.product_id = p.id
            WHERE p.is_active = true
            ORDER BY days_idle DESC, p.sku
            """,
            as_of_d,
        )

    items = []
    for r in rows:
        d = dict(r)
        if d.get("sell_price") is not None: d["sell_price"] = Decimal(str(d["sell_price"]))
        items.append(InventoryAgingItem(**d))

    summary = Counter(i.bucket for i in items)
    return InventoryAgingReportOut(
        as_of=as_of_d,
        items=items,
        summary={k: summary[k] for k in ("0_30", "31_60", "61_90", "90_plus")},
    )

@router.get("/stock-valuation", response_model=StockValuationReportOut)
async def stock_valuation_report(ctx: TenantCtxDep, _auth: AccountantDep):
    """
    Returns inventory value based on Weighted Average Cost (WAC).
    """
    async with ctx.transaction() as conn:
        rows = await conn.fetch(
            """
            SELECT sku, name_en, name_bn, stock_quantity, wac_cost,
                   (stock_quantity * wac_cost) as total_value
            FROM tenant_data.products
            WHERE is_active = true AND stock_quantity > 0
            ORDER BY total_value DESC
            """
        )
    
    items = []
    total_inv_value = Decimal("0")
    for r in rows:
        items.append(StockValuationItem(
            sku=r['sku'],
            name_en=r['name_en'],
            name_bn=r['name_bn'],
            stock_quantity=Decimal(str(r['stock_quantity'])),
            wac_cost=Decimal(str(r['wac_cost'])),
            total_value=Decimal(str(r['total_value']))
        ))
        total_inv_value += Decimal(str(r['total_value']))
    
    return StockValuationReportOut(total_inventory_value=total_inv_value, items=items)

@router.get("/vat-register", response_model=VatRegisterReportOut)
async def vat_register_report(
    ctx: TenantCtxDep, 
    _auth: AccountantDep,
    start_date: date = Query(...),
    end_date: date = Query(...)
):
    """
    Summarized Mushak 6.3 VAT Sales Register.
    """
    async with ctx.transaction() as conn:
        rows = await conn.fetch(
            """
            SELECT invoice_no, invoice_date, buyer_name_en, 
                    SUM(qty) as total_qty, 
                    SUM(taxable_value) as total_taxable, 
                    SUM(vat_amount) as total_vat, 
                    SUM(discount_amount) as total_discount,
                    SUM(total_amount) as total_gross
            FROM tenant_data.vat_sales_register_lines
            WHERE invoice_date BETWEEN $1 AND $2
            GROUP BY invoice_no, invoice_date, buyer_name_en
            ORDER BY invoice_date DESC, invoice_no DESC
            """,
            start_date, end_date
        )

    lines = []
    grand_taxable = Decimal("0")
    grand_vat = Decimal("0")
    grand_discount = Decimal("0")
    for r in rows:
        lines.append(VatRegisterLineOut(
            invoice_no=r['invoice_no'],
            invoice_date=r['invoice_date'],
            buyer_name_en=r['buyer_name_en'],
            qty=Decimal(str(r['total_qty'])),
            taxable_value=Decimal(str(r['total_taxable'])),
            vat_amount=Decimal(str(r['total_vat'])),
            discount_amount=Decimal(str(r['total_discount'])),
            total_amount=Decimal(str(r['total_gross']))
        ))
        grand_taxable += Decimal(str(r['total_taxable']))
        grand_vat += Decimal(str(r['total_vat']))
        grand_discount += Decimal(str(r['total_discount']))

    return VatRegisterReportOut(
        start_date=start_date,
        end_date=end_date,
        total_taxable_value=grand_taxable,
        total_vat_amount=grand_vat,
        total_discount_amount=grand_discount,
        lines=lines
    )

def _inventory_turnover(cogs_annual: Decimal, avg_inv_value: Decimal) -> Decimal:
    # A tenant with no stock value yet has no meaningful turnover.
    if avg_inv_value <= 0:
        return Decimal("0")
    return cogs_annual / avg_inv_value


@router.get("/business-analytics", response_model=BusinessAnalyticsOut)
async def business_analytics_report(ctx: TenantCtxDep, _auth: AccountantDep):
    """
    Calculates Inventory Turnover Ratio (ITR) and Economic Order Quantity (EOQ).
    """
    async with ctx.transaction() as conn:
        # Outbound sale movement costs are assigned by the FIFO valuation trigger.
        # Returned and cancelled goods come back in at their sale cost, so net them off.
        cogs_30d = await conn.fetchval(
            """
            SELECT COALESCE(SUM(
                CASE WHEN transaction_type = 'out'
                     THEN quantity * COALESCE(unit_cost, 0)
                     ELSE -quantity * COALESCE(unit_cost, 0)
                END
            ), 0)
            FROM tenant_data.stock_transactions
            WHERE (
                (transaction_type = 'out' AND reference_type = 'sale')
                OR (transaction_type = 'in' AND reference_type IN ('return', 'sale_cancel'))
              )
              AND created_at > now() - interval '30 days'
            """
        )
        cogs_annual = Decimal(str(cogs_30d)) * 12

        # Average Inventory Value (simplified: current value)
        avg_inv_value = await conn.fetchval(
            "SELECT COALESCE(SUM(stock_quantity * wac_cost), 0) FROM tenant_data.products WHERE is_active = true"
        )
        avg_inv_value = Decimal(str(avg_inv_value))

        itr = _inventory_turnover(cogs_annual, avg_inv_value)

        # EOQ for top 5 moving products
        # D = Annual Demand, S = BDT 500 (fixed order cost), H = 15% of WAC cost (holding cost)
        product_demand = await conn.fetch(
            """
            SELECT p.sku, p.wac_cost,
                   GREATEST(COALESCE(SUM(CASE WHEN st.transaction_type = 'out' THEN st.quantity
                                              ELSE -st.quantity END), 0), 0) as demand_30d
            FROM tenant_data.products p
            LEFT JOIN tenant_data.stock_transactions st
              ON st.product_id = p.id
             AND ((st.transaction_type = 'out' AND st.reference_type = 'sale')
                  OR (st.transaction_type = 'in' AND st.reference_type IN ('return', 'sale_cancel')))
             AND st.created_at > now() - interval '30 days'
            GROUP BY p.sku, p.wac_cost
            ORDER BY demand_30d DESC LIMIT 5
            """
        )

    eoq_list = []
    import math
    for p in product_demand:
        D = float(p['demand_30d']) * 12
        S = 500.0
        H = float(p['wac_cost']) * 0.15
        if H > 0:
            eoq = math.sqrt((2 * D * S) / H)
            eoq_list.append({"sku": p['sku'], "eoq": round(eoq, 2)})

    return BusinessAnalyticsOut(
        inventory_turnover_ratio=itr,
        average_inventory_value=avg_inv_value,
        cogs_annualized=cogs_annual,
        eoq_recommendations=eoq_list
    )

def _workbook(title: str, headers: list[str], rows) -> io.BytesIO:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = title
    ws.append(headers)
    for row in rows:
        ws.append([float(value) if isinstance(value, Decimal) else value for value in row])
        # A name such as "=HYPERLINK(...)" is text, never a formula.
        for cell in ws[ws.max_row]:
            if cell.data_type == "f":
                cell.data_type = "s"

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    return output


def _vat_register_workbook(rows) -> io.BytesIO:
    keys = ("invoice_no", "invoice_date", "buyer_name_en", "tin", "description_en", "qty", "taxable_value",
            "vat_amount", "discount_amount", "total_amount")
    return _workbook(
        "Mushak 6.3 Register",
        ["Invoice No", "Date", "Buyer Name", "BIN / NID / TIN", "Description", "Qty", "Taxable Value", "VAT",
         "Discount", "Total"],
        ([r[key] for key in keys] for r in rows),
    )


def _xlsx(output: io.BytesIO, filename: str) -> StreamingResponse:
    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@router.get("/vat-register/export/excel")
async def vat_register_excel_export(
    ctx: TenantCtxDep, 
    _auth: AccountantDep,
    start_date: date = Query(...),
    end_date: date = Query(...)
):
    """
    Exports Mushak 6.3 Register to Excel.
    """
    async with ctx.transaction() as conn:
        rows = await conn.fetch(
            "SELECT * FROM tenant_data.vat_sales_register_lines WHERE invoice_date BETWEEN $1 AND $2 ORDER BY invoice_date",
            start_date, end_date
        )

    # A year of sales takes seconds to write; other requests go on meanwhile.
    output = await run_in_threadpool(_vat_register_workbook, rows)

    return _xlsx(output, f"mushak_6_3_register_{start_date}_to_{end_date}.xlsx")


@router.get("/mushak-6-10", response_model=VatRegisterReportOut)
async def mushak_6_10_report(
    ctx: TenantCtxDep, 
    _auth: AccountantDep,
    month: int = Query(..., ge=1, le=12),
    year: int = Query(..., ge=2000)
):
    """
    NBR Mushak 6.10: Monthly report for transactions >= BDT 200,000.
    """
    async with ctx.transaction() as conn:
        rows = await conn.fetch(
            """
            SELECT i.invoice_no, i.created_at::date as invoice_date, 
                    COALESCE(i.buyer_name_en, c.name_en) as buyer_name_en,
                    i.buyer_address_en as buyer_address,
                    COALESCE(i.buyer_bin, i.buyer_nid, i.buyer_tin) as buyer_number,
                    SUM(l.qty) as total_qty,
                    i.subtotal as total_taxable, 
                    i.total_vat as total_vat, 
                    i.discount as total_discount,
                    i.total_amount as total_gross
            FROM tenant_data.invoices i
            LEFT JOIN tenant_data.customers c ON i.customer_id = c.id
            JOIN tenant_data.invoice_lines l ON l.invoice_id = i.id
            WHERE EXTRACT(MONTH FROM i.created_at) = $1
                AND EXTRACT(YEAR FROM i.created_at) = $2
                AND i.total_amount >= $3
                AND i.status NOT IN ('draft', 'cancelled')
                AND NOT i.is_opening
            GROUP BY i.id, i.invoice_no, i.created_at, c.name_en, i.subtotal, i.total_vat, i.discount, i.total_amount
            ORDER BY i.created_at DESC
            """,
            month, year, HIGH_VALUE
        )

    lines = [
        VatRegisterLineOut(
            invoice_no=r['invoice_no'],
            invoice_date=r['invoice_date'],
            buyer_name_en=r['buyer_name_en'],
            buyer_address=r['buyer_address'],
            buyer_number=r['buyer_number'],
            qty=Decimal(str(r['total_qty'])),
            taxable_value=Decimal(str(r['total_taxable'])),
            vat_amount=Decimal(str(r['total_vat'])),
            discount_amount=Decimal(str(r['total_discount'])),
            total_amount=Decimal(str(r['total_gross']))
        ) for r in rows
    ]

    return VatRegisterReportOut(
        start_date=date(year, month, 1),
        end_date=date(year, month, calendar.monthrange(year, month)[1]),
        total_taxable_value=sum(l.taxable_value for l in lines) if lines else Decimal("0"),
        total_vat_amount=sum(l.vat_amount for l in lines) if lines else Decimal("0"),
        total_discount_amount=sum(l.discount_amount for l in lines) if lines else Decimal("0"),
        lines=lines
    )


@router.get("/mushak-6-1", response_model=VatRegisterReportOut)
async def mushak_6_1_report(
    ctx: TenantCtxDep, 
    _auth: AccountantDep,
    start_date: date = Query(...),
    end_date: date = Query(...)
):
    """
    NBR Mushak 6.1: Monthly Purchase Register.
    """
    async with ctx.transaction() as conn:
        rows = await conn.fetch(
            """
            SELECT po.po_no as invoice_no, po.created_at::date as invoice_date,
                    s.name_en as buyer_name_en,
                    SUM(l.qty) as total_qty,
                    SUM(l.line_total) as total_taxable,
                    ROUND(COALESCE(SUM(l.line_total * COALESCE(p.vat_rate_pct, 0) / 100.0), 0), 2) as total_vat,
                    SUM(l.line_total) + ROUND(COALESCE(SUM(l.line_total * COALESCE(p.vat_rate_pct, 0) / 100.0), 0), 2) as total_gross
            FROM tenant_data.purchase_orders po
            JOIN tenant_data.suppliers s ON po.supplier_id = s.id
            JOIN tenant_data.po_lines l ON l.po_id = po.id
            LEFT JOIN tenant_data.products p ON p.id = l.product_id
            WHERE po.created_at::date BETWEEN $1 AND $2 AND NOT po.is_opening
            GROUP BY po.id, po.po_no, po.created_at, s.name_en
            ORDER BY po.created_at DESC
            """,
            start_date, end_date
        )

    lines = [
        VatRegisterLineOut(
            invoice_no=r['invoice_no'],
            invoice_date=r['invoice_date'],
            buyer_name_en=r['buyer_name_en'],
            qty=Decimal(str(r['total_qty'])),
            taxable_value=Decimal(str(r['total_taxable'])),
            vat_amount=Decimal(str(r['total_vat'])),
            total_amount=Decimal(str(r['total_gross']))
        ) for r in rows
    ]

    return VatRegisterReportOut(
        start_date=start_date,
        end_date=end_date,
        total_taxable_value=sum(l.taxable_value for l in lines) if lines else Decimal("0"),
        total_vat_amount=sum(l.vat_amount for l in lines) if lines else Decimal("0"),
        lines=lines
    )
