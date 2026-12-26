from __future__ import annotations
from datetime import date
from decimal import Decimal
import asyncpg
from fastapi import APIRouter, HTTPException, Query
from fastapi.encoders import jsonable_encoder
from core.clock import shop_today
from core.tenant_context import TenantCtxDep
from core.dependencies import BranchDep, StaffDep
from schemas import ExpenseCreate
from schemas.admin_ops import ExpenseListOut
from services.ledger import EXPENSES, money_account, post_pair
from services.payment_settlement import once_per_request, request_id_used

router = APIRouter(prefix="/v1/tenant/expenses", tags=["finance"])

_ADMIN_ROWS = """
    SELECT e.*, c.name_en AS category_name, COALESCE(s.full_name, s.username) AS paid_staff_name
    FROM tenant_data.expenses e
    JOIN tenant_data.expense_categories c ON e.category_id = c.id
    LEFT JOIN tenant_data.staff s ON s.id = e.paid_staff_id
    WHERE {in_range}
    ORDER BY e.expense_date DESC, e.created_at DESC, e.id
    LIMIT $3 OFFSET $4
"""

# Pay to staff is one line per day without a name, a method or who entered it; only the admin sees each.
_STAFF_ROWS = """
    SELECT * FROM (
        SELECT e.*, c.name_en AS category_name
        FROM tenant_data.expenses e
        JOIN tenant_data.expense_categories c ON e.category_id = c.id
        WHERE e.paid_staff_id IS NULL AND {in_range}
        UNION ALL
        SELECT (jsonb_populate_record(NULL::tenant_data.expenses, jsonb_build_object(
                    'id', min(e.id::text), 'tenant_id', min(e.tenant_id::text), 'category_id', e.category_id,
                    'amount', SUM(e.amount), 'description', 'Salary', 'expense_date', e.expense_date,
                    'created_at', max(e.created_at)))).*, min(c.name_en) AS category_name
        FROM tenant_data.expenses e
        JOIN tenant_data.expense_categories c ON e.category_id = c.id
        WHERE e.paid_staff_id IS NOT NULL AND {in_range}
        GROUP BY e.expense_date, e.category_id
    ) lines
    ORDER BY expense_date DESC, created_at DESC, id
    LIMIT $3 OFFSET $4
"""

@router.get("/categories")
async def list_categories(ctx: TenantCtxDep, _auth: StaffDep):
    from core.config import get_settings
    settings = get_settings()

    if ctx.dedicated_db is None and settings.testing:
        from utils.seed_loader import _tenant
        cats = _tenant(ctx.subdomain or "demo").get("accounting", {}).get("expenses", [])
        seen = list({e["category"] for e in cats})
        return {"items": [
            {"id": f"cat-{i}", "name_en": c, "name_bn": c, "code": c[:4].upper()}
            for i, c in enumerate(seen, start=1)
        ]}

    async with ctx.transaction() as conn:
        rows = await conn.fetch("SELECT * FROM tenant_data.expense_categories ORDER BY name_en")
    return {"items": [dict(r) for r in rows]}

@router.get("", response_model=ExpenseListOut)
async def list_expenses(
    ctx: TenantCtxDep,
    auth: StaffDep,
    date_from: date | None = None,
    date_to: date | None = None,
    limit: int | None = Query(None, ge=1, le=500, description="Left out, every expense of the range"),
    offset: int = Query(0, ge=0),
):
    from core.config import get_settings
    settings = get_settings()

    if date_from and date_to and date_to < date_from:
        raise HTTPException(status_code=422, detail="date_to is before date_from")

    if ctx.dedicated_db is None and settings.testing:
        from utils.seed_loader import expenses as seed_expenses
        items = seed_expenses(ctx.subdomain or "demo")
        return {"items": items, "total": sum(Decimal(e["amount"]) for e in items), "by_category": []}

    in_range = "($1::date IS NULL OR e.expense_date >= $1) AND ($2::date IS NULL OR e.expense_date <= $2)"
    async with ctx.transaction() as conn:
        rows = await conn.fetch(
            (_ADMIN_ROWS if auth["role"] == "admin" else _STAFF_ROWS).format(in_range=in_range),
            date_from, date_to, limit, offset,
        )
        by_category = await conn.fetch(
            f"""
            SELECT c.id AS category_id, c.name_en, c.name_bn, SUM(e.amount) AS total
            FROM tenant_data.expenses e
            JOIN tenant_data.expense_categories c ON e.category_id = c.id
            WHERE {in_range}
            GROUP BY c.id
            ORDER BY total DESC, c.name_en
            """,
            date_from, date_to,
        )
    return {
        # Encoded here, so an amount stays the JSON number it was before the sums were added.
        "items": jsonable_encoder([dict(r) for r in rows]),
        "total": sum((r["total"] for r in by_category), Decimal(0)),
        "by_category": [dict(r) for r in by_category],
    }

@router.post("", status_code=201)
async def create_expense(ctx: TenantCtxDep, body: ExpenseCreate, auth: StaffDep, branch: BranchDep):
    try:
        return await once_per_request(body.request_id, lambda: _save_expense(ctx, body, auth, branch))
    except asyncpg.ForeignKeyViolationError:
        raise HTTPException(status_code=404, detail="Expense category not found")


async def _save_expense(ctx, body: ExpenseCreate, auth, branch) -> dict:
    spent_on = body.expense_date or shop_today()
    async with ctx.transaction() as conn:
        if body.request_id:
            earlier = await conn.fetchrow(
                "SELECT id, amount, created_at, category_id, payment_method, expense_date"
                " FROM tenant_data.expenses WHERE request_id = $1",
                body.request_id,
            )
            if earlier:
                # A retry without a date may come after midnight, so only a date that was sent counts.
                if (
                    (earlier["category_id"], earlier["amount"], earlier["payment_method"])
                    != (body.category_id, body.amount, body.payment_method)
                    or body.expense_date not in (None, earlier["expense_date"])
                ):
                    raise request_id_used()
                return {key: earlier[key] for key in ("id", "amount", "created_at")}

        branch_id = await branch.resolve(conn)
        row = await conn.fetchrow(
            """
            INSERT INTO tenant_data.expenses (
                tenant_id, category_id, amount, description, staff_id, request_id, payment_method, expense_date
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
            RETURNING id, amount, created_at
            """,
            ctx.tenant_id, body.category_id, body.amount, body.description, auth["uid"], body.request_id,
            body.payment_method, spent_on,
        )
        await post_pair(
            conn, ctx, ref_type="expense", ref_id=row["id"], debit=EXPENSES, credit=money_account(body.payment_method),
            amount=body.amount, text=body.description or "Business Expense", entry_date=spent_on,
            branch_id=branch_id, created_by=auth["uid"],
        )
    return dict(row)
