"""Purchase, expense, stock and money reports for a period (U14)."""
from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Query

from core.dependencies import AccountantDep
from core.tenant_context import TenantCtxDep
from routers.reports import _check_branch, _check_days
from services.report_files import FileFormat, Lang, report_file

router = APIRouter(prefix="/v1/tenant/reports", tags=["reports"])

PAGE_SIZE = 50
ZERO = Decimal("0")
_PERIOD = "{at} >= $1::date AND {at} < $2::date + 1"


def _page(rows: list[dict], page: int) -> dict:
    first = (page - 1) * PAGE_SIZE
    return {"rows": rows[first:first + PAGE_SIZE], "count": len(rows), "page": page, "page_size": PAGE_SIZE}


def _columns(*columns: str) -> list[dict]:
    """"name:kind" for each: the web names the column, and formats it by its kind."""
    return [dict(zip(("key", "kind"), column.split(":"), strict=True)) for column in columns]


def _sum(rows, key: str) -> Decimal:
    return sum((row[key] for row in rows), ZERO)


def _cells(rows: list[dict], columns: list[dict]) -> list[list]:
    return [[row.get(column["key"]) for column in columns] for row in rows]


def _quantities(columns: list[dict]) -> tuple[int, ...]:
    return tuple(i for i, column in enumerate(columns) if column["kind"] == "qty")


_PURCHASE_SQL = f"""
    WITH moves AS (
        SELECT r.supplier_invoice_date AS day, l.product_id, o.supplier_id, l.qty, l.qty * l.unit_cost AS value,
               l.other_cost, l.vat_amount AS vat, 0::numeric AS returned_qty, 0::numeric AS returns
        FROM tenant_data.purchase_receipt_lines l
        JOIN tenant_data.purchase_receipts r ON r.id = l.receipt_id
        JOIN tenant_data.purchase_orders o ON o.id = r.po_id
        WHERE NOT o.is_opening AND r.supplier_invoice_date BETWEEN $1 AND $2
          AND ($3::uuid IS NULL OR r.branch_id = $3)
        UNION ALL
        SELECT st.created_at::date, st.product_id, n.supplier_id, 0, 0, 0, 0, st.quantity, st.quantity * st.unit_cost
        FROM tenant_data.stock_transactions st
        JOIN tenant_data.debit_notes n ON n.id = st.reference_id
        WHERE st.reference_type = 'purchase_return' AND st.voided_at IS NULL
          AND {_PERIOD.format(at="st.created_at")} AND ($3::uuid IS NULL OR st.branch_id = $3)
    )
    SELECT {{key}} AS key, {{label}} AS label, SUM(m.qty) AS qty, ROUND(SUM(m.value), 4) AS value,
           SUM(m.other_cost) AS other_cost, SUM(m.vat) AS vat,
           SUM(m.returned_qty) AS returned_qty, ROUND(SUM(m.returns), 4) AS returns,
           ROUND(SUM(m.value), 4) - ROUND(SUM(m.returns), 4) AS net
    FROM moves m
    JOIN tenant_data.products p ON p.id = m.product_id
    LEFT JOIN tenant_data.suppliers s ON s.id = m.supplier_id
    LEFT JOIN tenant_data.product_categories c ON c.id = p.category_id
    GROUP BY 1, 2
    ORDER BY {{order}}
"""
# by: what rows are grouped by, what they are called, the order, and the column's name in a file.
_PURCHASE_BY = {
    "day": ("m.day::text", "m.day::text", "1", "Date"),
    "supplier": ("m.supplier_id::text", "s.name_en", "net DESC, 2", "Supplier"),
    "product": ("p.id::text", "p.name_en", "net DESC, 2", "Product"),
    "category": ("c.id::text", "c.name_en", "net DESC, 2", "Category"),
}


@router.get("/purchases")
async def purchases(
    ctx: TenantCtxDep, auth: AccountantDep, date_from: date, date_to: date,
    by: Literal["day", "supplier", "product", "category"] = "day", branch_id: UUID | None = None,
    page: int = Query(1, ge=1), format: FileFormat = "json", lang: Lang = "en",
):
    """Goods received by the date of the supplier's invoice, what was sent back, and what has not arrived.

    The value is what the goods cost in stock: other cost is in it, and so is VAT the shop could not claim.
    """
    _check_days(date_from, date_to)
    key, label, order, heading = _PURCHASE_BY[by]
    async with ctx.transaction() as conn:
        await _check_branch(conn, branch_id)
        rows = [dict(r) for r in await conn.fetch(
            _PURCHASE_SQL.format(key=key, label=label, order=order), date_from, date_to, branch_id,
        )]
        waiting = await conn.fetchval(
            f"""SELECT COALESCE(SUM(total_amount - COALESCE(received_total, 0)), 0)
                FROM tenant_data.purchase_orders
                WHERE status IN ('sent', 'partially_received') AND NOT is_opening AND {_PERIOD.format(at="created_at")}""",
            date_from, date_to,
        )
    columns = _columns("label:text", "qty:qty", "value:money", "other_cost:money", "vat:money",
                       "returned_qty:qty", "returns:money", "net:money")
    totals = {name: _sum(rows, name) for name in ("value", "other_cost", "vat", "returns", "net")}
    if branch_id is None:  # an order has no branch until it is received
        totals["not_received"] = waiting
    if format != "json":
        lines = _cells(rows, columns)
        lines.append(["Total", None, *(totals[name] for name in ("value", "other_cost", "vat")), None,
                      totals["returns"], totals["net"]])
        return await report_file(
            ctx, auth, format, lang, title="Purchases", name=f"purchases_{date_from}_to_{date_to}",
            headers=[heading, "Quantity", "Value", "Other cost", "Input VAT", "Returned", "Returns", "Net"], rows=lines,
            period=(date_from, date_to), qty=_quantities(columns),
        )
    return {"columns": columns, "totals": totals, **_page(rows, page)}


# Only an admin sees who was paid a salary. Others get one line for a day, category and branch.
_EXPENSE_SQL = """
    WITH spent AS (
        SELECT e.expense_date AS date, e.category_id, c.name_en AS category, e.amount, e.description,
               e.payment_method AS method, e.payee, e.paid_staff_id, e.created_at,
               (SELECT l.branch_id FROM tenant_data.ledger_entries l
                WHERE l.reference_type = 'expense' AND l.reference_id = e.id AND l.branch_id IS NOT NULL
                LIMIT 1) AS branch_id
        FROM tenant_data.expenses e
        LEFT JOIN tenant_data.expense_categories c ON c.id = e.category_id
        WHERE e.voided_at IS NULL AND e.expense_date BETWEEN $1 AND $2
    ),
    kept AS (SELECT * FROM spent WHERE $3::uuid IS NULL OR branch_id = $3),
    seen AS (
        SELECT date, category, branch_id, amount, description, method, payee, created_at
        FROM kept WHERE $4 OR paid_staff_id IS NULL
        UNION ALL
        SELECT date, category, branch_id, SUM(amount), 'Salary', method, NULL, MAX(created_at)
        FROM kept WHERE NOT $4 AND paid_staff_id IS NOT NULL
        GROUP BY date, category_id, category, branch_id, method
    )
    SELECT s.date, s.category, b.name AS branch, s.method, s.payee, s.description, s.amount
    FROM seen s LEFT JOIN tenant_data.branches b ON b.id = s.branch_id
    ORDER BY s.date, s.created_at, s.description
"""


@router.get("/expenses")
async def expenses(
    ctx: TenantCtxDep, auth: AccountantDep, date_from: date, date_to: date,
    by: Literal["day", "category", "branch", "method"] = "category", branch_id: UUID | None = None,
    page: int = Query(1, ge=1), format: FileFormat = "json", lang: Lang = "en",
):
    """Money spent, grouped, with the rows behind each total."""
    _check_days(date_from, date_to)
    name = "date" if by == "day" else by
    async with ctx.transaction() as conn:
        await _check_branch(conn, branch_id)
        rows = [dict(r) for r in await conn.fetch(
            _EXPENSE_SQL, date_from, date_to, branch_id, auth["role"] == "admin",
        )]
    grouped: dict = {}
    for row in rows:
        grouped[row[name]] = grouped.get(row[name], ZERO) + row["amount"]
    groups = [{"label": str(label) if label is not None else None, "amount": amount}
              for label, amount in sorted(grouped.items(), key=lambda item: str(item[0] or ""))]
    totals = {"amount": _sum(rows, "amount")}
    # The rows of one group together, so each total can be checked against them.
    rows.sort(key=lambda row: str(row[name] or ""))
    columns = _columns(
        "date:date", "category:text", "branch:text", "method:text", "payee:text", "description:text", "amount:money",
    )
    if format != "json":
        lines = _cells(rows, columns)
        lines.append(["Total", None, None, None, None, None, totals["amount"]])
        return await report_file(
            ctx, auth, format, lang, title="Expenses", name=f"expenses_{date_from}_to_{date_to}",
            headers=["Date", "Category", "Branch", "Method", "Party", "Description", "Amount"], rows=lines,
            period=(date_from, date_to),
        )
    return {"columns": columns, "totals": totals, "groups": groups, **_page(rows, page)}


# What adds to stock. "adjustment" is an older type that only ever added.
_INWARD = "('in', 'receive', 'return_in', 'gift_in', 'transfer_in', 'adjustment')"
_SIGNED = f"CASE WHEN st.transaction_type IN {_INWARD} THEN st.quantity ELSE -st.quantity END"
# Who wrote a movement is in the audit log. $1 to $3 are the period and branch, $4 a SKU, $5 a reason, $6 a staff id.
_MOVES = f"""
    WITH moves AS (
        SELECT st.id, st.created_at, st.product_id, p.sku, p.name_en AS product, {_SIGNED} AS qty, st.unit_cost,
               COALESCE(st.reason_code, st.transaction_type::text) AS reason, a.changed_by AS staff_id
        FROM tenant_data.stock_transactions st
        JOIN tenant_data.products p ON p.id = st.product_id
        LEFT JOIN LATERAL (
            SELECT changed_by FROM tenant_data.audit_log
            WHERE table_name = 'tenant_data.stock_transactions' AND action = 'INSERT' AND record_id = st.id
            LIMIT 1
        ) a ON true
        WHERE st.voided_at IS NULL AND st.created_at < $2::date + 1
          AND ($3::uuid IS NULL OR st.branch_id = $3) AND ($4::text IS NULL OR p.sku = $4)
    )
"""


@router.get("/stock-movements")
async def stock_movements(
    ctx: TenantCtxDep, auth: AccountantDep, date_from: date, date_to: date,
    view: Literal["products", "lines"] = "products", branch_id: UUID | None = None, sku: str | None = None,
    reason: str | None = None, staff_id: str | None = None,
    page: int = Query(1, ge=1), format: FileFormat = "json", lang: Lang = "en",
):
    """Opening, in, out and closing for each product; or each movement, with its reason and who made it."""
    _check_days(date_from, date_to)
    if reason or staff_id:
        view = "lines"
    async with ctx.transaction() as conn:
        await _check_branch(conn, branch_id)
        staff = [dict(r) for r in await conn.fetch(
            "SELECT id::text AS id, full_name AS name FROM tenant_data.staff ORDER BY full_name",
        )]
        if view == "products":
            rows = [dict(r) for r in await conn.fetch(
                _MOVES + """
                SELECT sku, product,
                       COALESCE(SUM(qty) FILTER (WHERE created_at < $1::date), 0) AS opening,
                       COALESCE(SUM(qty) FILTER (WHERE created_at >= $1::date AND qty > 0), 0) AS "in",
                       COALESCE(-SUM(qty) FILTER (WHERE created_at >= $1::date AND qty < 0), 0) AS "out",
                       SUM(qty) AS closing
                FROM moves GROUP BY product_id, sku, product
                HAVING SUM(qty) <> 0 OR COUNT(*) FILTER (WHERE created_at >= $1::date) > 0
                ORDER BY product, sku""",
                date_from, date_to, branch_id, sku,
            )]
        else:
            rows = [dict(r) for r in await conn.fetch(
                _MOVES + """
                SELECT m.id::text AS id, m.created_at::date AS date, m.sku, m.product, m.reason,
                       s.full_name AS staff, m.qty, m.unit_cost
                FROM moves m LEFT JOIN tenant_data.staff s ON s.id::text = m.staff_id
                WHERE m.created_at >= $1::date AND ($5::text IS NULL OR m.reason = $5)
                  AND ($6::text IS NULL OR m.staff_id = $6)
                ORDER BY m.created_at, m.id""",
                date_from, date_to, branch_id, sku, reason, staff_id,
            )]
    if view == "products":
        columns = _columns("sku:text", "product:text", "opening:qty", "in:qty", "out:qty", "closing:qty")
        headers = ["SKU", "Product", "Opening", "In", "Out", "Closing"]
        totals = {name: _sum(rows, name) for name in ("opening", "in", "out", "closing")}
    else:
        columns = _columns(
            "date:date", "sku:text", "product:text", "reason:text", "staff:text", "qty:qty", "unit_cost:money",
        )
        headers = ["Date", "SKU", "Product", "Reason", "Staff", "Quantity", "Unit cost"]
        totals = {"qty": _sum(rows, "qty")}
    if format != "json":
        lines = _cells(rows, columns)
        lines.append([
            "Total" if i == 0 else totals.get(column["key"]) for i, column in enumerate(columns)
        ])
        return await report_file(
            ctx, auth, format, lang, title="Stock movements", name=f"stock_movements_{date_from}_to_{date_to}",
            headers=headers, rows=lines, period=(date_from, date_to), qty=_quantities(columns),
        )
    return {"columns": columns, "totals": totals, "staff": staff, **_page(rows, page)}


# Damage, expiry, gifts and other goods that left by hand, and count differences (a surplus is negative).
# Goods that came in free are listed apart: they are not a loss.
_LOSS_SQL = f"""
    WITH moves AS (
        SELECT CASE WHEN st.reference_type = 'stock_count' THEN 'count'
                    ELSE COALESCE(st.reason_code, st.transaction_type::text) END AS reason,
               st.product_id,
               CASE WHEN st.transaction_type IN {_INWARD} THEN -st.quantity ELSE st.quantity END AS qty,
               st.unit_cost,
               st.reference_type = 'manual' AND st.transaction_type IN ('gift_in', 'return_in') AS free
        FROM tenant_data.stock_transactions st
        WHERE st.voided_at IS NULL AND {_PERIOD.format(at="st.created_at")}
          AND ($3::uuid IS NULL OR st.branch_id = $3)
          AND (st.reference_type = 'stock_count' OR (st.reference_type = 'manual'
               AND st.transaction_type IN ('out', 'damage', 'return_out', 'gift_out', 'expired',
                                           'gift_in', 'return_in')))
    )
    SELECT m.free, m.reason, p.sku, p.name_en AS product, SUM(m.qty) AS qty,
           ROUND(SUM(m.qty * m.unit_cost), 4) AS cost
    FROM moves m JOIN tenant_data.products p ON p.id = m.product_id
    GROUP BY m.free, m.reason, p.id, p.sku, p.name_en
    ORDER BY m.reason, p.name_en, p.sku
"""


@router.get("/stock-losses")
async def stock_losses(
    ctx: TenantCtxDep, auth: AccountantDep, date_from: date, date_to: date, branch_id: UUID | None = None,
    page: int = Query(1, ge=1), format: FileFormat = "json", lang: Lang = "en",
):
    """Quantity and cost of what was lost, by reason and product."""
    _check_days(date_from, date_to)
    async with ctx.transaction() as conn:
        await _check_branch(conn, branch_id)
        found = [dict(r) for r in await conn.fetch(_LOSS_SQL, date_from, date_to, branch_id)]
    rows = [row for row in found if not row.pop("free")]
    free = [row for row in found if row not in rows]
    groups = [
        {"label": reason, "qty": _sum(part, "qty"), "cost": _sum(part, "cost")}
        for reason in dict.fromkeys(row["reason"] for row in rows)
        for part in [[row for row in rows if row["reason"] == reason]]
    ]
    totals = {"qty": _sum(rows, "qty"), "cost": _sum(rows, "cost")}
    received = {"qty": -_sum(free, "qty"), "cost": -_sum(free, "cost")}
    columns = _columns("reason:text", "sku:text", "product:text", "qty:qty", "cost:money")
    if format != "json":
        lines = _cells(rows, columns)
        lines.append(["Total", None, None, totals["qty"], totals["cost"]])
        return await report_file(
            ctx, auth, format, lang, title="Stock losses", name=f"stock_losses_{date_from}_to_{date_to}",
            headers=["Reason", "SKU", "Product", "Quantity", "Cost"], rows=lines, period=(date_from, date_to),
            qty=(3,),
        )
    return {"columns": columns, "totals": totals, "groups": groups, "received_free": received, **_page(rows, page)}


_COLLECTION_SQL = f"""
    WITH money AS (
        SELECT c.id, c.collection_date::date AS date, c.payment_method AS method, c.amount AS collected,
               0::numeric AS paid, 'collection' AS kind
        FROM tenant_data.customer_collections c
        WHERE c.voided_at IS NULL AND {_PERIOD.format(at="c.collection_date")}
        UNION ALL
        SELECT s.id, s.created_at::date, s.payment_method, 0, s.amount, 'supplier_payment'
        FROM tenant_data.supplier_payments s
        WHERE s.voided_at IS NULL AND s.payment_method <> 'vat_deducted' AND {_PERIOD.format(at="s.created_at")}
    )
    SELECT m.date, m.method, SUM(m.collected) AS collected, SUM(m.paid) AS paid
    FROM money m
    WHERE $3::uuid IS NULL OR EXISTS (
        SELECT 1 FROM tenant_data.ledger_entries l
        WHERE l.reference_type = m.kind AND l.reference_id = m.id AND l.branch_id = $3
    )
    GROUP BY m.date, m.method
    ORDER BY m.date, m.method
"""


@router.get("/collections")
async def collections(
    ctx: TenantCtxDep, auth: AccountantDep, date_from: date, date_to: date, branch_id: UUID | None = None,
    page: int = Query(1, ge=1), format: FileFormat = "json", lang: Lang = "en",
):
    """Money taken from customers' dues and paid to suppliers, by day and method."""
    _check_days(date_from, date_to)
    async with ctx.transaction() as conn:
        await _check_branch(conn, branch_id)
        rows = [dict(r) for r in await conn.fetch(_COLLECTION_SQL, date_from, date_to, branch_id)]
    totals = {name: _sum(rows, name) for name in ("collected", "paid")}
    columns = _columns("date:date", "method:text", "collected:money", "paid:money")
    if format != "json":
        lines = _cells(rows, columns)
        lines.append(["Total", None, totals["collected"], totals["paid"]])
        return await report_file(
            ctx, auth, format, lang, title="Collections", name=f"collections_{date_from}_to_{date_to}",
            headers=["Date", "Method", "Collected", "Paid"], rows=lines, period=(date_from, date_to),
        )
    return {"columns": columns, "totals": totals, **_page(rows, page)}
