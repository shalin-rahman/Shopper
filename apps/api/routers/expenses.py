from __future__ import annotations
from calendar import monthrange
from datetime import date
from decimal import Decimal
from typing import Literal
import asyncpg
from uuid import UUID
from fastapi import APIRouter, File, HTTPException, Query, Response, UploadFile
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel, Field
from core.modules import require_module
from core.clock import shop_today
from core.tenant_context import TenantCtxDep
from core.dependencies import AdminDep, BranchDep, ManagerDep, StaffDep
from schemas import ExpenseCreate
from schemas.admin_ops import ExpenseListOut, ExpenseTemplateIn, ExpenseTemplateRecord
from services import voids
from services.ledger import BANK_METHODS, EXPENSES, money_account_for, post_pair
from services.payment_settlement import once_per_request, request_id_used

router = APIRouter(prefix="/v1/tenant/expenses", tags=["finance"], dependencies=[require_module("expenses")])

_VOIDED_BY = """(SELECT COALESCE(v.full_name, v.username) FROM tenant_data.staff v WHERE v.id = e.voided_by)"""


class ExpenseEdit(voids.VoidRequest):
    """A field left out keeps what the old row has."""

    category_id: UUID | None = None
    amount: Decimal | None = Field(default=None, gt=0, max_digits=18, decimal_places=2)
    description: str | None = Field(default=None, max_length=500)
    payment_method: Literal["cash", "bank", "check", "bkash", "nagad", "rocket", "card"] | None = None
    bank_account_id: UUID | None = None
    expense_date: date | None = None
    payee: str | None = Field(default=None, max_length=120)
    reference_no: str | None = Field(default=None, max_length=60)

_EACH_ROW = f"""
    SELECT e.*, c.name_en AS category_name, COALESCE(s.full_name, s.username) AS paid_staff_name,
           {_VOIDED_BY} AS voided_by_name,
           EXISTS (SELECT 1 FROM tenant_data.expense_receipts r WHERE r.expense_id = e.id) AS has_receipt
    FROM tenant_data.expenses e
    JOIN tenant_data.expense_categories c ON e.category_id = c.id
    LEFT JOIN tenant_data.staff s ON s.id = e.paid_staff_id
"""

_ADMIN_ROWS = f"""{_EACH_ROW}
    WHERE {{in_range}} AND {voids.current_only('expenses', 'e')}
    ORDER BY e.expense_date DESC, e.created_at DESC, e.id
    LIMIT $3 OFFSET $4
"""

# Pay to staff is one line per day without a name, a method or who entered it; only the admin sees each.
_STAFF_ROWS = f"""
    SELECT * FROM (
        SELECT e.*, c.name_en AS category_name, {_VOIDED_BY} AS voided_by_name,
               EXISTS (SELECT 1 FROM tenant_data.expense_receipts r WHERE r.expense_id = e.id) AS has_receipt
        FROM tenant_data.expenses e
        JOIN tenant_data.expense_categories c ON e.category_id = c.id
        WHERE e.paid_staff_id IS NULL AND {{in_range}} AND {voids.current_only('expenses', 'e')}
        UNION ALL
        SELECT (jsonb_populate_record(NULL::tenant_data.expenses, jsonb_build_object(
                    'id', min(e.id::text), 'tenant_id', min(e.tenant_id::text), 'category_id', e.category_id,
                    'amount', SUM(e.amount), 'description', 'Salary', 'expense_date', e.expense_date,
                    'created_at', max(e.created_at)))).*, min(c.name_en) AS category_name, NULL::text AS voided_by_name,
               NULL::boolean AS has_receipt
        FROM tenant_data.expenses e
        JOIN tenant_data.expense_categories c ON e.category_id = c.id
        WHERE e.paid_staff_id IS NOT NULL AND e.voided_at IS NULL AND {{in_range}}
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
        # A staff line that sums a day's pay replaces nothing, so only the admin sees the old versions of pay.
        rows = await voids.with_earlier(conn, rows, _EACH_ROW, "e")
        by_category = await conn.fetch(
            f"""
            SELECT c.id AS category_id, c.name_en, c.name_bn, SUM(e.amount) AS total
            FROM tenant_data.expenses e
            JOIN tenant_data.expense_categories c ON e.category_id = c.id
            WHERE e.voided_at IS NULL AND {in_range}
            GROUP BY c.id
            ORDER BY total DESC, c.name_en
            """,
            date_from, date_to,
        )
    return {
        # Encoded here, so an amount stays the JSON number it was before the sums were added.
        "items": jsonable_encoder(rows),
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

        await _require_active(conn, body.category_id)
        branch_id = await branch.resolve(conn)
        row = await _insert_expense(
            conn, ctx, auth, branch_id, category_id=body.category_id, amount=body.amount,
            description=body.description, method=body.payment_method, spent_on=spent_on,
            payee=body.payee, reference_no=body.reference_no, request_id=body.request_id,
            bank_account_id=body.bank_account_id,
        )
    return dict(row)


async def _require_active(conn, category_id: UUID) -> None:
    """A switched-off category stays on old expenses and takes no new one."""
    active = await conn.fetchval(
        "SELECT is_active FROM tenant_data.expense_categories WHERE id = $1", category_id,
    )
    if active is False:
        raise HTTPException(status_code=409, detail="This category is switched off")


async def _insert_expense(
    conn, ctx, auth, branch_id, *, category_id, amount, description, method, spent_on, payee=None,
    reference_no=None, request_id=None, template_id=None, template_month=None, bank_account_id=None,
):
    """The row and its ledger pair. The ledger is written last."""
    row = await conn.fetchrow(
        """
        INSERT INTO tenant_data.expenses (
            tenant_id, category_id, amount, description, staff_id, request_id, payment_method, expense_date,
            payee, reference_no, template_id, template_month
        ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12)
        RETURNING id, amount, created_at
        """,
        ctx.tenant_id, category_id, amount, description, auth["uid"], request_id, method, spent_on,
        payee, reference_no, template_id, template_month,
    )
    await post_pair(
        conn, ctx, ref_type="expense", ref_id=row["id"], debit=EXPENSES, credit=await money_account_for(conn, ctx, method, bank_account_id),
        amount=amount, text=description or payee or "Business Expense", entry_date=spent_on,
        branch_id=branch_id, created_by=auth["uid"],
    )
    return row


MAX_RECEIPT = 300 * 1024


def _image_type(data: bytes) -> str | None:
    """Told from the content; the name and the header of the upload are not trusted."""
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


async def _visible_expense(conn, expense_id: UUID, auth) -> None:
    """Pay to staff is the admin's alone, so is its receipt."""
    found = await conn.fetchrow("SELECT paid_staff_id FROM tenant_data.expenses WHERE id = $1", expense_id)
    if not found or (found["paid_staff_id"] and auth["role"] != "admin"):
        raise HTTPException(status_code=404, detail="Expense not found")


@router.put("/{expense_id}/receipt", status_code=204)
async def put_receipt(ctx: TenantCtxDep, expense_id: UUID, auth: StaffDep, file: UploadFile = File(...)):
    data = await file.read(MAX_RECEIPT + 1)
    if len(data) > MAX_RECEIPT:
        raise HTTPException(status_code=422, detail="The photo is larger than 300 kB")
    mime = _image_type(data)
    if not mime:
        raise HTTPException(status_code=422, detail="Only a JPEG, PNG or WebP photo")
    async with ctx.transaction() as conn:
        await _visible_expense(conn, expense_id, auth)
        saved = await conn.fetchval(
            """
            INSERT INTO tenant_data.expense_receipts AS r (expense_id, tenant_id, mime, data)
            VALUES ($1, $2, $3, $4)
            ON CONFLICT (expense_id) DO UPDATE SET mime = excluded.mime, data = excluded.data
                WHERE $5 OR r.data = excluded.data
            RETURNING true
            """,
            expense_id, ctx.tenant_id, mime, data, auth["role"] in ("admin", "manager"),
        )
        if not saved:
            raise HTTPException(status_code=409, detail="It has a receipt. A manager can replace it")
    return Response(status_code=204)


@router.get("/{expense_id}/receipt", response_class=Response)
async def get_receipt(ctx: TenantCtxDep, expense_id: UUID, auth: StaffDep):
    async with ctx.transaction() as conn:
        await _visible_expense(conn, expense_id, auth)
        row = await conn.fetchrow(
            "SELECT mime, data FROM tenant_data.expense_receipts WHERE expense_id = $1", expense_id,
        )
    if not row:
        raise HTTPException(status_code=404, detail="No receipt")
    return Response(
        content=bytes(row["data"]), media_type=row["mime"],
        headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "private, no-store"},
    )


_TEMPLATES = """
    SELECT t.id, t.category_id, c.name_en AS category_name, c.name_bn AS category_name_bn, t.amount,
           t.payee, t.method, t.day_of_month, t.is_active
    FROM tenant_data.expense_templates t
    JOIN tenant_data.expense_categories c ON c.id = t.category_id
"""


@router.get("/templates")
async def list_templates(ctx: TenantCtxDep, _auth: StaffDep):
    async with ctx.transaction() as conn:
        rows = await conn.fetch(_TEMPLATES + " ORDER BY t.is_active DESC, t.day_of_month, c.name_en, t.id")
    return [dict(r) for r in rows]


@router.get("/templates/due")
async def due_templates(ctx: TenantCtxDep, _auth: StaffDep):
    """The active templates that have no expense yet for this month."""
    today = shop_today()
    month = today.replace(day=1)
    last = monthrange(today.year, today.month)[1]
    async with ctx.transaction() as conn:
        rows = await conn.fetch(
            _TEMPLATES + """
            WHERE t.is_active AND NOT EXISTS (
                SELECT 1 FROM tenant_data.expenses e WHERE e.template_id = t.id AND e.template_month = $1 AND e.voided_at IS NULL)
            ORDER BY t.day_of_month, c.name_en, t.id
            """,
            month,
        )
    return [{**dict(r), "due_date": month.replace(day=min(r["day_of_month"], last))} for r in rows]


@router.post("/templates", status_code=201)
async def create_template(ctx: TenantCtxDep, body: ExpenseTemplateIn, _auth: ManagerDep):
    try:
        async with ctx.transaction() as conn:
            new_id = await conn.fetchval(
                """
                INSERT INTO tenant_data.expense_templates
                    (tenant_id, category_id, amount, payee, method, day_of_month, is_active)
                VALUES ($1, $2, $3, $4, $5, $6, $7) RETURNING id
                """,
                ctx.tenant_id, body.category_id, body.amount, body.payee, body.method,
                body.day_of_month, body.is_active,
            )
    except asyncpg.ForeignKeyViolationError:
        raise HTTPException(status_code=404, detail="Expense category not found")
    return {"id": new_id}


@router.put("/templates/{template_id}")
async def update_template(ctx: TenantCtxDep, template_id: UUID, body: ExpenseTemplateIn, _auth: ManagerDep):
    try:
        async with ctx.transaction() as conn:
            found = await conn.fetchval(
                """
                UPDATE tenant_data.expense_templates
                SET category_id = $2, amount = $3, payee = $4, method = $5, day_of_month = $6, is_active = $7
                WHERE id = $1 RETURNING id
                """,
                template_id, body.category_id, body.amount, body.payee, body.method,
                body.day_of_month, body.is_active,
            )
    except asyncpg.ForeignKeyViolationError:
        raise HTTPException(status_code=404, detail="Expense category not found")
    if not found:
        raise HTTPException(status_code=404, detail="Template not found")
    return {"id": found}


@router.post("/templates/{template_id}/record", status_code=201)
async def record_template(
    ctx: TenantCtxDep, template_id: UUID, body: ExpenseTemplateRecord, auth: StaffDep, branch: BranchDep,
):
    """Makes this month's expense from a template, dated today. A second press is refused."""
    today = shop_today()
    month = today.replace(day=1)
    twice = HTTPException(status_code=409, detail="This month's expense is already recorded")
    try:
        async with ctx.transaction() as conn:
            template = await conn.fetchrow(
                "SELECT category_id, amount, payee, method FROM tenant_data.expense_templates"
                " WHERE id = $1 AND is_active",
                template_id,
            )
            if not template:
                raise HTTPException(status_code=404, detail="Template not found")
            if await conn.fetchval(
                "SELECT 1 FROM tenant_data.expenses WHERE template_id = $1 AND template_month = $2 AND voided_at IS NULL",
                template_id, month,
            ):
                raise twice
            await _require_active(conn, template["category_id"])
            branch_id = await branch.resolve(conn)
            row = await _insert_expense(
                conn, ctx, auth, branch_id, category_id=template["category_id"],
                amount=body.amount or template["amount"], description=None, method=template["method"],
                spent_on=today, payee=template["payee"], template_id=template_id, template_month=month,
                bank_account_id=body.bank_account_id,
            )
    except asyncpg.UniqueViolationError:
        raise twice
    return dict(row)


async def _require_allowed(ctx, conn, expense_id: UUID, auth) -> None:
    """Pay to staff is changed by the admin alone."""
    paid = await conn.fetchval("SELECT paid_staff_id FROM tenant_data.expenses WHERE id = $1", expense_id)
    if paid and auth["role"] != "admin":
        raise HTTPException(status_code=403, detail="Only the admin can cancel a salary payment")


@router.post("/{expense_id}/void")
async def void_expense(ctx: TenantCtxDep, expense_id: UUID, body: voids.VoidRequest, auth: ManagerDep):
    row = await voids.void(
        ctx, "expenses", expense_id, auth, body, ref_type="expense",
        lock=lambda conn: _require_allowed(ctx, conn, expense_id, auth),
    )
    return dict(row)


@router.patch("/{expense_id}", status_code=201)
async def edit_expense(ctx: TenantCtxDep, expense_id: UUID, body: ExpenseEdit, auth: AdminDep):
    async def save(_joined, conn, old):
        value = voids.given(
            body, old, "category_id", "amount", "description", "payment_method", "expense_date",
            "payee", "reference_no",
        )
        method = value["payment_method"]
        bank_id, branch_id = await voids.old_money(conn, "expense", old["id"], "credit")
        if body.bank_account_id or method != old["payment_method"] or method not in BANK_METHODS:
            bank_id = body.bank_account_id
        if value["category_id"] != old["category_id"]:
            await _require_active(conn, value["category_id"])
        row = await _insert_expense(
            conn, ctx, auth, branch_id, category_id=value["category_id"], amount=value["amount"],
            description=value["description"] or None, method=method, spent_on=value["expense_date"],
            payee=value["payee"] or None, reference_no=value["reference_no"] or None,
            template_id=old["template_id"], template_month=old["template_month"], bank_account_id=bank_id,
        )
        await conn.execute(
            "UPDATE tenant_data.expenses SET paid_staff_id = $2 WHERE id = $1", row["id"], old["paid_staff_id"],
        )
        await conn.execute(
            "UPDATE tenant_data.expense_receipts SET expense_id = $2 WHERE expense_id = $1", old["id"], row["id"],
        )
        return row["id"]

    try:
        row = await voids.edit(ctx, "expenses", expense_id, auth, body, ref_type="expense", save=save)
    except asyncpg.ForeignKeyViolationError:
        raise HTTPException(status_code=404, detail="Expense category not found")
    return dict(row)


class ExpenseCategoryIn(BaseModel):
    name_en: str = Field(min_length=1, max_length=80)
    name_bn: str = Field(default="", max_length=80)


class ExpenseCategoryChange(BaseModel):
    name_en: str | None = Field(default=None, min_length=1, max_length=80)
    name_bn: str | None = Field(default=None, min_length=1, max_length=80)
    is_active: bool | None = None


@router.post("/categories", status_code=201)
async def create_category(ctx: TenantCtxDep, body: ExpenseCategoryIn, _auth: ManagerDep):
    name = body.name_en.strip()
    if not name:
        raise HTTPException(status_code=422, detail="Name must not be blank")
    try:
        async with ctx.transaction() as conn:
            new_id = await conn.fetchval(
                "INSERT INTO tenant_data.expense_categories (tenant_id, name_en, name_bn)"
                " VALUES ($1, $2, $3) RETURNING id",
                ctx.tenant_id, name, body.name_bn.strip() or name,
            )
    except asyncpg.UniqueViolationError:
        raise HTTPException(status_code=409, detail="Category already exists")
    return {"id": new_id}


@router.patch("/categories/{category_id}")
async def change_category(ctx: TenantCtxDep, category_id: UUID, body: ExpenseCategoryChange, _auth: ManagerDep):
    try:
        async with ctx.transaction() as conn:
            row = await conn.fetchrow(
                """
                UPDATE tenant_data.expense_categories
                SET name_en = COALESCE($2, name_en), name_bn = COALESCE($3, name_bn),
                    is_active = COALESCE($4, is_active)
                WHERE id = $1 RETURNING id, name_en, name_bn, is_active
                """,
                category_id, (body.name_en or "").strip() or None, (body.name_bn or "").strip() or None,
                body.is_active,
            )
    except asyncpg.UniqueViolationError:
        raise HTTPException(status_code=409, detail="Category already exists")
    if not row:
        raise HTTPException(status_code=404, detail="Expense category not found")
    return dict(row)
