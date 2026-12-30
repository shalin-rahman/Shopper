from __future__ import annotations
from datetime import date, datetime, timezone
from uuid import UUID
import asyncpg
from fastapi import APIRouter, HTTPException
from passlib.context import CryptContext
from starlette.concurrency import run_in_threadpool
from core.config import get_settings
from core.superuser import reject_reserved_username
from core.clock import shop_today
from core.tenant_context import TenantCtxDep
from core.dependencies import AdminDep, BranchChoice, BranchDep, ManagerDep, StaffDep
from schemas import StaffCreate, StaffUpdate
from schemas.admin_ops import StaffPaymentCreate, StaffPayOut
from services import login_limit
from services.password_rules import refuse_weak_password
from services.ledger import EXPENSES, money_account_for, post_pair
from services.payment_settlement import once_per_request, request_id_used

router = APIRouter(prefix="/v1/tenant/staff", tags=["management"])
_DETAILS = ("phone", "email", "address", "joined_on", "emergency_contact", "monthly_salary")
# The expense list, the books and the journals show these rows by this word only, never by a name.
SALARY = "Salary"
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

@router.get("")
async def list_staff(ctx: TenantCtxDep, auth: ManagerDep):
    from core.config import get_settings
    settings = get_settings()

    if ctx.dedicated_db is None and settings.testing:
        from utils.seed_loader import staff as seed_staff
        return {"items": seed_staff(ctx.subdomain or "demo")}

    async with ctx.transaction() as conn:
        rows = await conn.fetch(
            "SELECT id, username, full_name, role, is_active, branch_id, phone, email, address, joined_on,"
            " emergency_contact, monthly_salary FROM tenant_data.staff"
        )
    items = [dict(r) for r in rows]
    if auth["role"] != "admin":
        for item in items:
            del item["monthly_salary"]
    return {"items": items}


@router.get("/pay", response_model=StaffPayOut)
async def staff_pay(ctx: TenantCtxDep, _auth: AdminDep, month: date):
    """Salary, paid so far (advances count) and left, for one month."""
    month = month.replace(day=1)
    async with ctx.transaction() as conn:
        rows = await conn.fetch(
            """
            SELECT s.id AS staff_id, COALESCE(s.full_name, s.username) AS full_name, s.monthly_salary,
                   COALESCE(SUM(e.amount), 0) AS paid, s.monthly_salary - COALESCE(SUM(e.amount), 0) AS left
            FROM tenant_data.staff s
            LEFT JOIN tenant_data.expenses e ON e.paid_staff_id = s.id AND e.pay_month = $1 AND e.voided_at IS NULL
            WHERE s.username <> $2
            GROUP BY s.id
            HAVING s.is_active OR COUNT(e.id) > 0
            ORDER BY 2, 1
            """,
            month, get_settings().superuser_username.strip().lower(),
        )
    return {"month": month, "items": [dict(r) for r in rows]}


@router.post("/{staff_id}/payments", status_code=201)
async def pay_staff(
    ctx: TenantCtxDep, staff_id: UUID, body: StaffPaymentCreate, auth: AdminDep, branch: BranchDep,
):
    """An expense in the Salary category. Paying more than is left is allowed: the page asks first."""
    return await once_per_request(body.request_id, lambda: _save_payment(ctx, staff_id, body, auth, branch))


async def _save_payment(ctx, staff_id, body: StaffPaymentCreate, auth, branch) -> dict:
    spent_on = body.expense_date or shop_today()
    async with ctx.transaction() as conn:
        earlier = await conn.fetchrow(
            "SELECT id, amount, created_at, paid_staff_id, pay_month, pay_kind, payment_method, expense_date"
            " FROM tenant_data.expenses WHERE request_id = $1",
            body.request_id,
        )
        if earlier:
            sent = (staff_id, body.amount, body.pay_month, body.pay_kind, body.payment_method)
            saved = tuple(earlier[key] for key in ("paid_staff_id", "amount", "pay_month", "pay_kind", "payment_method"))
            if saved != sent or body.expense_date not in (None, earlier["expense_date"]):
                raise request_id_used()
            return {key: earlier[key] for key in ("id", "amount", "created_at")}

        if not await conn.fetchval("SELECT 1 FROM tenant_data.staff WHERE id = $1", staff_id):
            raise HTTPException(status_code=404, detail="Staff member not found")
        branch_id = await branch.resolve(conn)
        await conn.execute(
            "INSERT INTO tenant_data.expense_categories (tenant_id, name_en, name_bn) VALUES ($1, $2, $3)"
            " ON CONFLICT (tenant_id, name_en) DO NOTHING",
            ctx.tenant_id, SALARY, "বেতন",
        )
        category_id = await conn.fetchval(
            "SELECT id FROM tenant_data.expense_categories WHERE name_en = $1", SALARY)
        row = await conn.fetchrow(
            """
            INSERT INTO tenant_data.expenses (
                tenant_id, category_id, amount, description, staff_id, request_id, payment_method, expense_date,
                paid_staff_id, pay_month, pay_kind
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
            RETURNING id, amount, created_at
            """,
            ctx.tenant_id, category_id, body.amount, SALARY, auth["uid"], body.request_id, body.payment_method,
            spent_on, staff_id, body.pay_month, body.pay_kind,
        )
        await post_pair(
            conn, ctx, ref_type="expense", ref_id=row["id"], debit=EXPENSES,
            credit=await money_account_for(conn, ctx, body.payment_method, body.bank_account_id), amount=body.amount, text=SALARY, entry_date=spent_on,
            branch_id=branch_id, created_by=auth["uid"],
        )
    return dict(row)

@router.post("", status_code=201)
async def create_staff(ctx: TenantCtxDep, body: StaffCreate, auth: StaffDep):
    if auth["role"] != "admin":
        raise HTTPException(status_code=403, detail="Only admins can create staff")
    reject_reserved_username(body.username, get_settings())
    refuse_weak_password(body.password, body.username, ctx.subdomain)

    pwd_hash = await run_in_threadpool(pwd_context.hash, body.password)
    branch_id = body.branch_id
    try:
        async with ctx.transaction() as conn:
            # No branch_id means the main branch. A given one must be an active branch.
            if branch_id is not None:
                branch_id = await BranchChoice(branch_id).resolve(conn)
            row = await conn.fetchrow(
                """
                INSERT INTO tenant_data.staff (tenant_id, username, password_hash, full_name, role, branch_id,
                    phone, email, address, joined_on, emergency_contact, monthly_salary)
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12)
                RETURNING id, username, role, branch_id
                """,
                ctx.tenant_id, body.username, pwd_hash, body.full_name or body.username, body.role, branch_id,
                *(getattr(body, name) for name in _DETAILS),
            )
    except asyncpg.UniqueViolationError:
        raise HTTPException(status_code=409, detail="Username already exists")
    return dict(row)


@router.patch("/{staff_id}")
async def update_staff(ctx: TenantCtxDep, staff_id: UUID, body: StaffUpdate, auth: StaffDep):
    if auth["role"] != "admin":
        raise HTTPException(status_code=403, detail="Only admins can update staff")

    update_branch = "branch_id" in body.model_fields_set
    pwd_hash = await run_in_threadpool(pwd_context.hash, body.password) if body.password else None
    async with ctx.transaction() as conn:
        # Lock the active admins first, so two of them cannot remove each other at once.
        # The platform owner's row does not count: the shop needs an admin of its own.
        admins = await conn.fetch(
            """
            SELECT id FROM tenant_data.staff
            WHERE role = 'admin' AND is_active AND username <> $1
            ORDER BY id
            FOR NO KEY UPDATE
            """,
            get_settings().superuser_username.strip().lower(),
        )
        existing = await conn.fetchrow(
            "SELECT id, username, branch_id FROM tenant_data.staff WHERE id = $1 FOR NO KEY UPDATE",
            staff_id,
        )
        if not existing:
            raise HTTPException(status_code=404, detail="Staff member not found")
        if body.password:
            refuse_weak_password(body.password, existing["username"], ctx.subdomain)
        stops_being_admin = body.is_active is False or body.role not in (None, "admin")
        if stops_being_admin and [a["id"] for a in admins] == [staff_id]:
            raise HTTPException(status_code=409, detail="The shop needs at least one active admin")
        # Taken after the lock: see the FOR SHARE in routers.auth.login.
        ends_sessions = pwd_hash is not None or body.is_active is False
        valid_from = datetime.now(timezone.utc) if ends_sessions else None

        next_branch = existing["branch_id"]
        if update_branch:
            if body.branch_id is not None:
                next_branch = await BranchChoice(body.branch_id).resolve(conn)
            else:
                next_branch = None

        row = await conn.fetchrow(
            """
            UPDATE tenant_data.staff
            SET full_name = COALESCE($2, full_name),
                role = COALESCE($3, role),
                is_active = COALESCE($4, is_active),
                branch_id = $5,
                password_hash = COALESCE($6, password_hash),
                sessions_valid_from = COALESCE($7, sessions_valid_from),
                updated_at = now()
            WHERE id = $1
            RETURNING id, username, full_name, role, is_active, branch_id
            """,
            staff_id,
            body.full_name,
            body.role,
            body.is_active,
            next_branch,
            pwd_hash,
            valid_from,
        )
        # A detail that was sent is stored, also when it was emptied. The names come from _DETAILS only.
        sent = [name for name in _DETAILS if name in body.model_fields_set]
        if sent:
            row = await conn.fetchrow(
                "UPDATE tenant_data.staff SET "
                + ", ".join(f"{name} = ${n}" for n, name in enumerate(sent, start=2))
                + " WHERE id = $1 RETURNING id, username, full_name, role, is_active, branch_id",
                staff_id, *(getattr(body, name) for name in sent),
            )
    if pwd_hash is not None:
        await login_limit.clear_account(ctx.request, ctx.tenant_id, row["username"])
    return dict(row)
