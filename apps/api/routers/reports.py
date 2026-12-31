from __future__ import annotations
import calendar
from datetime import date
from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
import io
import openpyxl
from starlette.concurrency import run_in_threadpool
from schemas import (
    InventoryAgingItem, InventoryAgingReportOut, 
    StockValuationItem, StockValuationReportOut,
    VatRegisterLineOut, VatRegisterReportOut, PurchaseSaleBookOut,
    BusinessAnalyticsOut, MethodMoneyOut, SalesSummaryOut,
    SalesByDayOut, SalesTotalsOut, SalesBreakdownOut, DueAgesOut
)
from core.clock import shop_today
from services.purchase_sale_book import book_lines
from services.report_files import FileFormat, Lang, report_file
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
        WHERE s.source NOT IN ('collection', 'advance') AND s.status = 'completed' AND i.status <> 'cancelled'
        UNION ALL
        -- An advance counts on the day it was taken, and its return on the day it was given back.
        SELECT payment_method, amount, 0, created_at, branch_id FROM tenant_data.invoice_advances
        UNION ALL
        SELECT return_method, 0, amount, returned_at, branch_id FROM tenant_data.invoice_advances
        WHERE status = 'returned'
        UNION ALL
        -- A collection has no branch of its own: its journal has.
        SELECT payment_method, amount, 0, collection_date::timestamptz,
               (SELECT l.branch_id FROM tenant_data.ledger_entries l
                WHERE l.reference_type = 'collection' AND l.reference_id = c.id LIMIT 1)
        FROM tenant_data.customer_collections c
        WHERE c.voided_at IS NULL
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
           (SELECT ROUND(COALESCE(SUM(quantity_remaining * unit_cost), 0), 2) FROM tenant_data.cost_layers) AS stock_value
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


async def _after_returns(conn, tenant_id) -> bool:
    """The shop's choice (D39): sales before returns, the default, or after them."""
    return bool(await conn.fetchval(
        "SELECT sales_after_returns FROM platform.tenant_settings WHERE tenant_id = $1", tenant_id))


def _which(after: bool) -> str:
    return "after returns" if after else "before returns"


@router.get("/summary", response_model=SalesSummaryOut)
async def sales_summary(ctx: TenantCtxDep, _auth: AccountantDep, date_from: date, date_to: date):
    """Sales, returns and money of a range of days, and the stock held now."""
    _check_range(date_from, date_to)
    async with ctx.transaction() as conn:
        totals = await conn.fetchrow(_SALES_SQL, date_from, date_to, None)
        money = await conn.fetch(_MONEY_SQL, date_from, date_to, None)
        after = await _after_returns(conn, ctx.tenant_id)
    totals = dict(totals)
    if after:
        totals["sales_total"] -= totals["returns_total"]
    return SalesSummaryOut(
        date_from=date_from, date_to=date_to, after_returns=after, **totals,
        collected=[MethodMoneyOut(**dict(row)) for row in money],
    )


@router.get("/sales-by-day", response_model=SalesByDayOut)
async def sales_by_day(
    ctx: TenantCtxDep, auth: AccountantDep, date_from: date, date_to: date,
    branch_id: UUID | None = None, format: FileFormat = "json", lang: Lang = "en",
):
    """One row for each day, days without sales included, and the totals. The totals equal /summary.

    Net sales, cost and profit are those of the books.
    """
    _check_days(date_from, date_to)
    async with ctx.transaction() as conn:
        await _check_branch(conn, branch_id)
        rows = [dict(row) for row in await conn.fetch(_BY_DAY_SQL, date_from, date_to, branch_id)]
        income = await daily_income(conn, date_from, date_to, branch_id)
        after = await _after_returns(conn, ctx.tenant_id)
    for row in rows:
        row["net_sales"], row["cost"] = income[row["day"]]
        row["profit"] = row["net_sales"] - row["cost"]
        if after:
            row["sales_total"] -= row["returns_total"]
    totals = {key: sum(row[key] for row in rows) for key in SalesTotalsOut.model_fields}
    if format != "json":
        # After returns, the "Sold" column already is the net one.
        headers = {"sales_count": "Sales", "sales_total": "Sold", "returns_total": "Returned", "net_total": "Net",
                   "vat_total": "VAT", "received": "Received", "refunded": "Refunded", "due_created": "Still due",
                   "net_sales": "Net sales", "cost": "Cost", "profit": "Profit"}
        keys = [key for key in totals if not (after and key == "net_total")]
        lines = [[row["day"], *(row[key] for key in keys)] for row in rows]
        return await report_file(
            ctx, auth, format, lang, title=f"Sales by day ({_which(after)})",
            name=f"sales_by_day_{date_from}_to_{date_to}", headers=["Date", *(headers[key] for key in keys)],
            rows=[*lines, ["Total", *(totals[key] for key in keys)]], period=(date_from, date_to),
        )
    return SalesByDayOut(date_from=date_from, date_to=date_to, days=rows, totals=totals, after_returns=after)


@router.get("/sales", response_model=SalesBreakdownOut)
async def sales_breakdown(
    ctx: TenantCtxDep, auth: AccountantDep, date_from: date, date_to: date,
    by: Literal["product", "category", "brand", "cashier", "salesperson", "branch", "method"] = "product",
    branch_id: UUID | None = None, format: FileFormat = "json", lang: Lang = "en",
):
    """Sales of a range of days in groups. Net sales adds up to sales income in the books."""
    _check_days(date_from, date_to)
    async with ctx.transaction() as conn:
        await _check_branch(conn, branch_id)
        rows, totals = await sales_by(conn, by, date_from, date_to, branch_id)
        after = await _after_returns(conn, ctx.tenant_id)
    for row in (*rows, totals):
        row["sales"] = row["net_sales"] + (0 if after else row["returns"])
    if format != "json":
        # Net sales is the books' figure, after returns. Before them, the sales are shown beside it.
        shown = [("quantity", "Quantity"), ("sales", f"Sales {_which(after)}")]
        if not after:
            shown += [("returns", "Returns"), ("net_sales", "Net sales")]
        shown += [("vat", "VAT"), ("cost", "Cost"), ("profit", "Profit")]
        if after:
            shown.append(("returns", "Returns"))
        lines = [[row["name"] or "-", *(row[key] for key, _ in shown)] for row in rows]
        return await report_file(
            ctx, auth, format, lang, title=f"Sales by {by} ({_which(after)})",
            name=f"sales_by_{by}_{date_from}_to_{date_to}", headers=[by.title(), *(title for _, title in shown)],
            rows=[*lines, ["Total", *(totals[key] for key, _ in shown)]], period=(date_from, date_to), qty=(1,),
        )
    return SalesBreakdownOut(by=by, date_from=date_from, date_to=date_to, rows=rows, totals=totals,
                             after_returns=after)


@router.get("/due-ages", response_model=DueAgesOut)
async def due_ages_report(
    ctx: TenantCtxDep, auth: AccountantDep, branch_id: UUID | None = None,
    format: FileFormat = "json", lang: Lang = "en",
):
    """What customers owe today, by the age of the invoices."""
    today = shop_today()
    async with ctx.transaction() as conn:
        await _check_branch(conn, branch_id)
        rows, totals = await due_ages(conn, today, branch_id)
    if format != "json":
        columns = (*BUCKETS, "total")
        lines = [[row["name"], row["phone"], *(row[key] for key in columns)] for row in rows]
        return await report_file(
            ctx, auth, format, lang, title="Dues by age", name=f"dues_by_age_{today}",
            headers=["Customer", "Phone", "0-30 days", "31-60 days", "61-90 days", "Over 90 days", "Total"],
            rows=[*lines, ["Total", "", *(totals[key] for key in columns)]], period=(today,),
        )
    return DueAgesOut(as_of=today, rows=rows, totals=totals)


_AGES = ("0_30", "31_60", "61_90", "90_plus")

# What is left of each cost layer, in a bucket by the layer's own date. $1 is the day ages are counted to.
_AGING_SQL = """
    WITH layers AS (
        SELECT product_id, quantity_remaining AS qty, created_at::date AS day,
               GREATEST(0, $1::date - created_at::date) AS age
        FROM tenant_data.cost_layers WHERE quantity_remaining > 0
    ),
    sold AS (
        SELECT product_id, MAX(created_at)::date AS day FROM tenant_data.stock_transactions
        WHERE reference_type = 'sale' AND voided_at IS NULL AND created_at < $1::date + 1
        GROUP BY product_id
    )
    SELECT p.sku, p.name_en, p.name_bn, p.unit, p.sell_price, MIN(l.day) AS reference_date,
           MAX(l.age)::int AS days_idle,
           COALESCE(SUM(l.qty) FILTER (WHERE l.age <= 30), 0) AS qty_0_30,
           COALESCE(SUM(l.qty) FILTER (WHERE l.age BETWEEN 31 AND 60), 0) AS qty_31_60,
           COALESCE(SUM(l.qty) FILTER (WHERE l.age BETWEEN 61 AND 90), 0) AS qty_61_90,
           COALESCE(SUM(l.qty) FILTER (WHERE l.age > 90), 0) AS qty_90_plus,
           CASE WHEN s.day IS NOT NULL THEN GREATEST(0, $1::date - s.day)::int END AS days_since_sale
    FROM layers l
    JOIN tenant_data.products p ON p.id = l.product_id
    LEFT JOIN sold s ON s.product_id = p.id
    GROUP BY p.id, s.day
    ORDER BY days_idle DESC, p.sku
"""


@router.get("/inventory-aging", response_model=InventoryAgingReportOut)
async def inventory_aging_report(
    ctx: TenantCtxDep, auth: AccountantDep, as_of: date | None = None,
    format: FileFormat = "json", lang: Lang = "en",
):
    """The stock held, by how long ago each part of it came in."""
    as_of_d = as_of or shop_today()
    async with ctx.transaction() as conn:
        rows = [dict(row) for row in await conn.fetch(_AGING_SQL, as_of_d)]
    items = []
    for row in rows:
        days = row["days_idle"]
        bucket = "0_30" if days <= 30 else "31_60" if days <= 60 else "61_90" if days <= 90 else "90_plus"
        items.append(InventoryAgingItem(**row, bucket=bucket))
    if format != "json":
        lines = [
            [i.sku, i.name_en, *(getattr(i, f"qty_{age}") for age in _AGES), i.days_since_sale] for i in items
        ]
        totals = [sum((getattr(i, f"qty_{age}") for i in items), Decimal("0")) for age in _AGES]
        return await report_file(
            ctx, auth, format, lang, title="Stock by age", name=f"inventory_aging_{as_of_d}",
            headers=["SKU", "Product", "0-30 days", "31-60 days", "61-90 days", "Over 90 days",
                     "Days since last sale"],
            rows=[*lines, ["Total", "", *totals, None]], period=(as_of_d,), qty=(2, 3, 4, 5),
        )
    return InventoryAgingReportOut(
        as_of=as_of_d,
        items=items,
        summary={age: sum(1 for item in items if getattr(item, f"qty_{age}") > 0) for age in _AGES},
    )


@router.get("/stock-valuation", response_model=StockValuationReportOut)
async def stock_valuation_report(
    ctx: TenantCtxDep, auth: AccountantDep, format: FileFormat = "json", lang: Lang = "en",
):
    """The stock held, at the cost of its cost layers, as on the home page and account 1200."""
    async with ctx.transaction() as conn:
        rows = await conn.fetch(
            """
            SELECT p.sku, p.name_en, p.name_bn, p.stock_quantity, p.wac_cost, COALESCE(v.value, 0) AS total_value
            FROM tenant_data.products p
            LEFT JOIN (
                SELECT product_id, SUM(quantity_remaining * unit_cost) AS value
                FROM tenant_data.cost_layers GROUP BY product_id
            ) v ON v.product_id = p.id
            WHERE (p.is_active AND p.stock_quantity > 0) OR v.value > 0
            ORDER BY total_value DESC, p.sku
            """
        )
    items = [StockValuationItem(**dict(r)) for r in rows]
    total = sum((item.total_value for item in items), Decimal("0")).quantize(Decimal("0.01"))
    if format != "json":
        lines = [[i.sku, i.name_en, i.stock_quantity, i.wac_cost, i.total_value] for i in items]
        today = shop_today()
        return await report_file(
            ctx, auth, format, lang, title="Stock value", name=f"stock_valuation_{today}",
            headers=["SKU", "Product", "Quantity", "Unit cost", "Value"],
            rows=[*lines, ["Total", "", None, None, total]], period=(today,), qty=(2,),
        )
    return StockValuationReportOut(total_inventory_value=total, items=items)


def _dates(
    start_date: date | None = None, end_date: date | None = None,
    date_from: date | None = None, date_to: date | None = None,
) -> tuple[date, date]:
    """The first and the last day, under the names the VAT reports began with or those of the other reports."""
    first, last = date_from or start_date, date_to or end_date
    if not first or not last:
        raise HTTPException(status_code=422, detail="date_from and date_to are required")
    return first, last


Dates = Annotated[tuple[date, date], Depends(_dates)]


async def _purchase_lines(conn, start: date, end: date, at_least: Decimal = Decimal("0")) -> list[VatRegisterLineOut]:
    """Goods that arrived, one line for each supplier's invoice, by its date and with the VAT entered from it."""
    rows = await conn.fetch(
        """
        SELECT COALESCE(r.supplier_invoice_no, o.po_no) AS invoice_no, r.supplier_invoice_date AS invoice_date,
               s.name_en AS buyer_name_en, s.address AS buyer_address, s.bin AS buyer_number, r.vat_entered,
               SUM(l.qty) AS qty, SUM(l.goods_value) AS taxable_value, SUM(l.vat_amount) AS vat_amount,
               SUM(l.goods_value + l.vat_amount) AS total_amount
        FROM tenant_data.purchase_receipts r
        JOIN tenant_data.purchase_receipt_lines l ON l.receipt_id = r.id
        JOIN tenant_data.purchase_orders o ON o.id = r.po_id
        JOIN tenant_data.suppliers s ON s.id = o.supplier_id
        WHERE r.supplier_invoice_date BETWEEN $1 AND $2 AND NOT o.is_opening
        GROUP BY r.id, o.id, s.id
        HAVING SUM(l.goods_value + l.vat_amount) >= $3
        ORDER BY r.supplier_invoice_date DESC, r.created_at DESC
        """,
        start, end, at_least,
    )
    return [VatRegisterLineOut(**dict(row)) for row in rows]


async def _vat_file(ctx, auth, fmt, lang, report: VatRegisterReportOut, *, title, name, party="Buyer Name", numbers=False):
    """The file of a VAT report. `numbers` adds the address and number that 6.10 has, and its part A."""
    headers = ["Invoice No", "Date", party, "Qty", "Taxable Value", "VAT", "Discount", "Total"]

    def cells(line):
        vat = line.vat_amount if line.vat_entered else "VAT not entered"
        row = [line.invoice_no, line.invoice_date, line.buyer_name_en, line.qty, line.taxable_value, vat,
               line.discount_amount, line.total_amount]
        if numbers:
            row[3:3] = [line.buyer_address, line.buyer_number]
        return row

    def total(lines):
        row = ["Total", None, None, None] + [
            sum((getattr(line, key) for line in lines), Decimal("0"))
            for key in ("taxable_value", "vat_amount", "discount_amount", "total_amount")
        ]
        if numbers:
            row[3:3] = [None, None]
        return row

    rows = [*map(cells, report.lines), total(report.lines)]
    if numbers:
        headers[2] = "Party"
        headers[3:3] = ["Address", "BIN / NID / TIN"]
        blank = [None] * (len(headers) - 1)
        rows = [["Purchases", *blank], *map(cells, report.purchases), total(report.purchases), ["Sales", *blank], *rows]
    return await report_file(
        ctx, auth, fmt, lang, title=title, name=name, headers=headers, rows=rows,
        period=(report.start_date, report.end_date), qty=(5 if numbers else 3,),
    )


@router.get("/vat-register", response_model=VatRegisterReportOut)
async def vat_register_report(
    ctx: TenantCtxDep, auth: AccountantDep, dates: Dates,
    format: FileFormat = "json", lang: Lang = "en",
):
    """
    Summarized Mushak 6.3 VAT Sales Register.
    """
    start_date, end_date = dates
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

    report = VatRegisterReportOut(
        start_date=start_date,
        end_date=end_date,
        total_taxable_value=grand_taxable,
        total_vat_amount=grand_vat,
        total_discount_amount=grand_discount,
        lines=lines
    )
    if format != "json":
        return await _vat_file(ctx, auth, format, lang, report, title="VAT register",
                               name=f"vat_register_{start_date}_to_{end_date}")
    return report

def _inventory_turnover(cogs_annual: Decimal, avg_inv_value: Decimal) -> Decimal:
    # A tenant with no stock value yet has no meaningful turnover.
    if avg_inv_value <= 0:
        return Decimal("0")
    return cogs_annual / avg_inv_value


@router.get("/business-analytics", response_model=BusinessAnalyticsOut)
async def business_analytics_report(
    ctx: TenantCtxDep, auth: AccountantDep, format: FileFormat = "json", lang: Lang = "en",
):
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
            "SELECT COALESCE(SUM(quantity_remaining * unit_cost), 0) FROM tenant_data.cost_layers"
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

    if format != "json":
        today = shop_today()
        return await report_file(
            ctx, auth, format, lang, title="Business analytics", name=f"business_analytics_{today}",
            headers=["Item", "Amount"], period=(today,),
            rows=[["Turnover ratio", itr], ["Average stock value", avg_inv_value],
                  ["Yearly cost of goods sold", cogs_annual],
                  *[[f"EOQ {row['sku']}", row["eoq"]] for row in eoq_list]],
        )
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
    ctx: TenantCtxDep, auth: AccountantDep,
    month: int = Query(..., ge=1, le=12),
    year: int = Query(..., ge=2000),
    format: FileFormat = "json", lang: Lang = "en",
):
    """
    NBR Mushak 6.10: Monthly report for purchases (part A) and sales >= BDT 200,000.
    """
    async with ctx.transaction() as conn:
        rows = await conn.fetch(
            """
            SELECT i.invoice_no, i.created_at::date as invoice_date, 
                    COALESCE(i.buyer_name_en, c.name_en) as buyer_name_en,
                    i.buyer_address_en as buyer_address,
                    COALESCE(i.buyer_bin, i.buyer_nid, i.buyer_tin) as buyer_number,
                    SUM(l.qty) as total_qty,
                    -- After the discount where the VAT was worked out there (D44).
                    i.subtotal - CASE WHEN bool_and(l.discount_share IS NOT NULL) THEN i.discount ELSE 0 END
                        as total_taxable,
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
        start, end = date(year, month, 1), date(year, month, calendar.monthrange(year, month)[1])
        bought = await _purchase_lines(conn, start, end, HIGH_VALUE)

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

    report = VatRegisterReportOut(
        start_date=start,
        end_date=end,
        total_taxable_value=sum(l.taxable_value for l in lines) if lines else Decimal("0"),
        total_vat_amount=sum(l.vat_amount for l in lines) if lines else Decimal("0"),
        total_discount_amount=sum(l.discount_amount for l in lines) if lines else Decimal("0"),
        lines=lines,
        purchases=bought,
    )
    if format != "json":
        return await _vat_file(ctx, auth, format, lang, report, title="Mushak 6.10",
                               name=f"mushak_6_10_{year}_{month:02}", numbers=True)
    return report


# The form's columns 2 to 26, in its order, with the row's field for each. Column 17 (supplementary duty) is empty.
_BOOK_COLUMNS = (
    ("Date", "date"), ("Opening qty", "opening_qty"), ("Opening value", "opening_value"),
    ("Purchase qty", "purchase_qty"), ("Purchase value", "purchase_value"), ("Total qty", "total_qty"),
    ("Total value", "total_value"), ("Seller Name", "seller_name"), ("Seller address", "seller_address"),
    ("Seller BIN / NID", "seller_number"), ("Purchase invoice no", "purchase_invoice_no"),
    ("Purchase date", "purchase_invoice_date"), ("Goods sold", "description"), ("Sold qty", "sold_qty"),
    ("Taxable Value", "taxable_value"), ("Supplementary duty", None), ("VAT", "vat_amount"),
    ("Buyer Name", "buyer_name"), ("Buyer address", "buyer_address"), ("Buyer BIN / NID", "buyer_number"),
    ("Sales invoice no", "sales_invoice_no"), ("Sales date", "sales_invoice_date"),
    ("Closing qty", "closing_qty"), ("Closing value at cost", "closing_value"), ("Remarks", "remarks"),
)


@router.get("/mushak-6-2-1", response_model=PurchaseSaleBookOut)
async def mushak_6_2_1_report(
    ctx: TenantCtxDep, auth: AccountantDep, dates: Dates,
    format: FileFormat = "json", lang: Lang = "en",
):
    """
    NBR Mushak 6.2.1: the purchase and sale book of each product, with opening and closing stock.
    """
    start_date, end_date = dates
    async with ctx.transaction() as conn:
        lines = await book_lines(conn, start_date, end_date)
    if format == "json":
        return PurchaseSaleBookOut(start_date=start_date, end_date=end_date, lines=lines)
    headers = ["Serial", "Product", "Unit", *[name for name, _ in _BOOK_COLUMNS]]
    rows = [
        [number, line["product_name"], line["unit"], *[line.get(field) for _, field in _BOOK_COLUMNS]]
        for number, line in enumerate(lines, 1)
    ]
    qty = tuple(i for i, name in enumerate(headers) if name.endswith(" qty"))
    return await report_file(ctx, auth, format, lang, title="Mushak 6.2.1",
                             name=f"mushak_6_2_1_{start_date}_to_{end_date}", headers=headers, rows=rows,
                             period=(start_date, end_date), qty=qty)


@router.get("/mushak-6-1", response_model=VatRegisterReportOut)
async def mushak_6_1_report(
    ctx: TenantCtxDep, auth: AccountantDep, dates: Dates,
    format: FileFormat = "json", lang: Lang = "en",
):
    """
    NBR Mushak 6.1: Monthly Purchase Register: goods received, by the date of the supplier's invoice.
    """
    start_date, end_date = dates
    async with ctx.transaction() as conn:
        lines = await _purchase_lines(conn, start_date, end_date)

    report = VatRegisterReportOut(
        start_date=start_date,
        end_date=end_date,
        total_taxable_value=sum(l.taxable_value for l in lines) if lines else Decimal("0"),
        total_vat_amount=sum(l.vat_amount for l in lines) if lines else Decimal("0"),
        lines=lines
    )
    if format != "json":
        return await _vat_file(ctx, auth, format, lang, report, title="Mushak 6.1",
                               name=f"mushak_6_1_{start_date}_to_{end_date}", party="Supplier")
    return report
