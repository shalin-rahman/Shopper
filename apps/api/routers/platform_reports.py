"""The platform owner's reports (U16): shops, billing, activity and changes.

Read only, on the migrate pool. The only amount of a shop is its net sales per month, and it is
read only when the shop agreed to the terms (V12). No answer holds customers, prices, costs or stock.
"""

from __future__ import annotations

import asyncio
import logging
from datetime import date, datetime, timedelta
from uuid import UUID

from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.concurrency import run_in_threadpool

from core.clock import SHOP_TZ
from routers.admin import PlatformAdminDep
from schemas.platform_report import ActivityReport, BillingReport, ChangesReport, ShopsReport
from services.migration_service import admin_connection
from services.report_files import MAX_FILE_ROWS, FileFormat, Lang, _excel

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/v1/admin/reports", tags=["platform-reports"])

PLATFORM = "Shopper"
OWN_DB_LIMIT = 4
OWN_DB_SECONDS = 5
CHANGES_SHOWN = 1000
SALES_MONTHS = 3  # this month and the two before

_BN = {
    "Shops": "দোকান", "Billing": "বিল", "Activity": "কার্যক্রম", "Changes": "পরিবর্তন",
    "Item": "বিষয়", "New": "নতুন", "Suspended": "স্থগিত", "Deleted": "মুছে ফেলা", "Count": "সংখ্যা",
    "Section": "অংশ", "Month or shop": "মাস বা দোকান", "Plan": "প্ল্যান", "Amount": "টাকা",
    "Date": "তারিখ", "Days overdue": "বকেয়া দিন", "Income": "আয়", "Expected monthly": "প্রত্যাশিত মাসিক ফি",
    "Trial ends": "ট্রায়াল শেষ", "Past due": "বকেয়া",
    "Code": "কোড", "Name": "নাম", "Status": "অবস্থা", "Database": "ডেটাবেস", "Last sale": "শেষ বিক্রি",
    "Invoices (30 days)": "ইনভয়েস (৩০ দিন)", "Active staff": "সক্রিয় কর্মী", "Branches": "শাখা",
    "Products": "পণ্য", "own": "নিজস্ব", "shared": "যৌথ", "not available": "পাওয়া যায়নি",
    "not agreed": "সম্মতি নেই",
    "From": "আগে", "To": "পরে", "By": "যিনি করেছেন",
    "pending": "অপেক্ষমাণ", "active": "সক্রিয়", "trialing": "ট্রায়ালে", "past_due": "বকেয়া",
    "suspended": "স্থগিত", "canceled": "বাতিল", "refused": "প্রত্যাখ্যাত", "deleted": "মুছে ফেলা",
}

_MONTHS_SQL = """
    SELECT to_char(at AT TIME ZONE 'Asia/Dhaka', 'YYYY-MM') AS month,
           COUNT(*) FILTER (WHERE kind = 'new') AS new,
           COUNT(DISTINCT shop) FILTER (WHERE kind = 'suspended') AS suspended,
           COUNT(*) FILTER (WHERE kind = 'deleted') AS deleted
    FROM (
        SELECT 'new' AS kind, id AS shop, created_at AS at FROM platform.tenants
        UNION ALL
        SELECT 'suspended', tenant_id, changed_at FROM tenant_data.audit_log
         WHERE table_name = 'platform.tenants' AND new_values->>'status' = 'suspended'
           AND old_values->>'status' IS DISTINCT FROM 'suspended'
        UNION ALL
        SELECT 'deleted', tenant_id, deleted_at FROM platform.tenant_deletions
    ) e
    GROUP BY 1 ORDER BY 1 DESC
"""

# A payment does not name its plan: it is counted under the shop's current one.
_INCOME_SQL = """
    SELECT to_char(COALESCE(b.paid_on, (b.transaction_date AT TIME ZONE 'Asia/Dhaka')::date), 'YYYY-MM') AS month,
           s.plan_name AS plan, SUM(b.amount) AS amount
    FROM platform.billing_transactions b
    LEFT JOIN platform.subscriptions s ON s.tenant_id = b.tenant_id AND s.status = 'active'
    WHERE b.cancelled_at IS NULL
    GROUP BY 1, 2 ORDER BY 1 DESC, 2
"""

_ACTIVITY_SQL = """
    SELECT (SELECT (max(created_at) AT TIME ZONE 'Asia/Dhaka')::date FROM tenant_data.invoices
             WHERE tenant_id = $1 AND status NOT IN ('draft', 'cancelled') AND NOT is_opening) AS last_sale,
           (SELECT COUNT(*) FROM tenant_data.invoices
             WHERE tenant_id = $1 AND status NOT IN ('draft', 'cancelled') AND NOT is_opening
               AND created_at >= $2) AS invoices_30d,
           (SELECT COUNT(*) FROM tenant_data.staff WHERE tenant_id = $1 AND is_active) AS active_staff,
           (SELECT COUNT(*) FROM tenant_data.branches WHERE tenant_id = $1 AND is_active) AS branches,
           (SELECT COUNT(*) FROM tenant_data.products WHERE tenant_id = $1 AND is_active) AS products
"""

_AGREED_SQL = "SELECT terms_version IS NOT NULL FROM platform.tenant_settings WHERE tenant_id = $1"

# Net sales as in services/sales_report.py: the sales income of the books, without VAT, less returns
# and cancelled sales. An opening due is not in it. entry_date is a Bangladesh date.
_SALES_SQL = """
    SELECT to_char(entry_date, 'YYYY-MM') AS month, SUM(credit - debit) AS amount
    FROM tenant_data.ledger_entries
    WHERE tenant_id = $1 AND account_code = '4000'
      AND reference_type IN ('sale', 'sale_cancel', 'credit_note')
      AND entry_date BETWEEN $2 AND $3
    GROUP BY 1
"""

_CHANGES_SQL = """
    SELECT a.changed_at AS at, t.subdomain AS code, a.old_values->>'status' AS from_status,
           a.new_values->>'status' AS to_status, a.changed_by::text AS by
    FROM tenant_data.audit_log a
    LEFT JOIN platform.tenants t ON t.id = a.tenant_id
    WHERE a.table_name = 'platform.tenants' AND a.new_values->>'status' IS NOT NULL
      AND a.old_values->>'status' IS DISTINCT FROM a.new_values->>'status'
    UNION ALL
    SELECT deleted_at, subdomain, status, 'deleted', deleted_by::text FROM platform.tenant_deletions
    ORDER BY at DESC LIMIT $1
"""


def _pool(request: Request):
    pool = getattr(request.app.state, "migrate_pool", None)
    if pool is None:
        raise HTTPException(status_code=503, detail="Migrate database pool not configured")
    return pool


def _today() -> date:
    return datetime.now(SHOP_TZ).date()


def _months() -> list[date]:
    """The first day of each month shown, newest first."""
    months = [_today().replace(day=1)]
    while len(months) < SALES_MONTHS:
        months.append((months[-1] - timedelta(days=1)).replace(day=1))
    return months


async def _file(fmt: str, lang: str, title: str, headers: list[str], rows: list) -> Response:
    if fmt == "pdf":
        raise HTTPException(422, "This report has no PDF. Ask for xlsx.")
    if len(rows) > MAX_FILE_ROWS:
        raise HTTPException(422, f"A file holds up to {MAX_FILE_ROWS} rows.")
    if lang == "bn":
        headers = [_BN.get(h, h) for h in headers]
        rows = [[_BN.get(v, v) if isinstance(v, str) else v for v in row] for row in rows]
    heading = _BN[title] if lang == "bn" else title
    data = await run_in_threadpool(
        _excel, {}, PLATFORM, lang == "bn", heading, headers, rows, (), "platform-admin", ()
    )
    return Response(
        data,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename=platform-{title.lower()}.xlsx"},
    )


@router.get("/shops", response_model=ShopsReport)
async def shops_report(
    request: Request, _: PlatformAdminDep, format: FileFormat = "json", lang: Lang = "en"
):
    async with _pool(request).acquire() as conn:
        statuses = await conn.fetch(
            "SELECT status, COUNT(*) AS count FROM platform.tenants GROUP BY status ORDER BY status"
        )
        months = await conn.fetch(_MONTHS_SQL)
    report = ShopsReport(statuses={r["status"]: r["count"] for r in statuses}, months=[dict(r) for r in months])
    if format == "json":
        return report
    rows = [[status, None, None, None, count] for status, count in report.statuses.items()]
    rows += [[m.month, m.new, m.suspended, m.deleted, None] for m in report.months]
    return await _file(format, lang, "Shops", ["Item", "New", "Suspended", "Deleted", "Count"], rows)


@router.get("/billing", response_model=BillingReport)
async def billing_report(
    request: Request, _: PlatformAdminDep, format: FileFormat = "json", lang: Lang = "en"
):
    async with _pool(request).acquire() as conn:
        income = await conn.fetch(_INCOME_SQL)
        expected = await conn.fetchval(
            "SELECT COALESCE(SUM(s.monthly_fee), 0) FROM platform.subscriptions s "
            "JOIN platform.tenants t ON t.id = s.tenant_id "
            "WHERE s.status = 'active' AND t.status IN ('active', 'past_due')"
        )
        trials = await conn.fetch(
            "SELECT subdomain AS code, display_name_en AS name, trial_ends_at FROM platform.tenants "
            "WHERE status = 'trialing' AND trial_ends_at >= now() AND trial_ends_at < now() + interval '14 days' "
            "ORDER BY trial_ends_at"
        )
        overdue = await conn.fetch(
            "SELECT subdomain AS code, display_name_en AS name, last_payment_failed_at FROM platform.tenants "
            "WHERE status = 'past_due' ORDER BY last_payment_failed_at NULLS LAST"
        )
    past_due = []
    for row in overdue:
        since = row["last_payment_failed_at"]
        since = since.astimezone(SHOP_TZ).date() if since else None
        past_due.append({
            "code": row["code"], "name": row["name"],
            "days_overdue": (_today() - since).days if since else None,
            "suspends_on": since + timedelta(days=14) if since else None,
        })
    report = BillingReport(
        income=[dict(r) for r in income],
        expected_monthly=expected,
        trials_ending=[
            {"code": r["code"], "name": r["name"], "ends_on": r["trial_ends_at"].astimezone(SHOP_TZ).date()}
            for r in trials
        ],
        past_due=past_due,
    )
    if format == "json":
        return report
    rows = [["Income", r.month, r.plan, r.amount, None, None] for r in report.income]
    rows.append(["Expected monthly", None, None, report.expected_monthly, None, None])
    rows += [["Trial ends", r.code, None, None, r.ends_on, None] for r in report.trials_ending]
    rows += [["Past due", r.code, None, None, r.suspends_on, r.days_overdue] for r in report.past_due]
    return await _file(
        format, lang, "Billing", ["Section", "Month or shop", "Plan", "Amount", "Date", "Days overdue"], rows
    )


async def _figures(conn, tenant_id: UUID) -> dict:
    since = datetime.combine(_today() - timedelta(days=29), datetime.min.time(), SHOP_TZ)
    figures = dict(await conn.fetchrow(_ACTIVITY_SQL, tenant_id, since))
    # Asked first: the total of a shop that has not agreed is never read.
    if not await conn.fetchval(_AGREED_SQL, tenant_id):
        return figures | {"agreed": False}
    months = _months()
    found = {r["month"]: r["amount"] for r in await conn.fetch(_SALES_SQL, tenant_id, months[-1], _today())}
    keys = [m.strftime("%Y-%m") for m in months]
    return figures | {"agreed": True, "sales": [{"month": k, "amount": found.get(k, 0)} for k in keys]}


async def _own_figures(limit: asyncio.Semaphore, db_name: str, tenant_id: UUID) -> dict:
    async def read() -> dict:
        async with admin_connection(db_name) as conn:
            return await _figures(conn, tenant_id)

    async with limit:
        try:
            return await asyncio.wait_for(read(), OWN_DB_SECONDS)
        except Exception as exc:  # one shop's database must not fail the report
            logger.warning("No activity figures from %s: %s", db_name, type(exc).__name__)
            return {"available": False}


@router.get("/activity", response_model=ActivityReport)
async def activity_report(
    request: Request, _: PlatformAdminDep, format: FileFormat = "json", lang: Lang = "en"
):
    pool = _pool(request)
    async with pool.acquire() as conn:
        tenants = await conn.fetch(
            "SELECT id, subdomain, display_name_en, status, dedicated_database_name "
            "FROM platform.tenants ORDER BY subdomain"
        )
        shared = {t["id"]: await _figures(conn, t["id"]) for t in tenants if not t["dedicated_database_name"]}
    # The rows such a shop left in the shared database are old: only its own database is read.
    own = [t for t in tenants if t["dedicated_database_name"]]
    limit = asyncio.Semaphore(OWN_DB_LIMIT)
    read = await asyncio.gather(*(_own_figures(limit, t["dedicated_database_name"], t["id"]) for t in own))
    figures = shared | {t["id"]: f for t, f in zip(own, read, strict=True)}
    months = [m.strftime("%Y-%m") for m in _months()]
    report = ActivityReport(sales_months=months, shops=[
        {
            "tenant_id": t["id"], "code": t["subdomain"], "name": t["display_name_en"], "status": t["status"],
            "database": "own" if t["dedicated_database_name"] else "shared", **figures[t["id"]],
        }
        for t in tenants
    ])
    if format == "json":
        return report
    rows = []
    for s in report.shops:
        sales = [m.amount for m in s.sales] if s.sales is not None else ["not agreed"] * len(months)
        values = [s.last_sale, s.invoices_30d, s.active_staff, s.branches, s.products, *sales]
        if not s.available:
            values = ["not available"] * len(values)
        rows.append([s.code, s.name, s.status, s.database, *values])
    headers = [
        "Code", "Name", "Status", "Database", "Last sale", "Invoices (30 days)", "Active staff", "Branches", "Products",
        *(f"{'নিট বিক্রি' if lang == 'bn' else 'Net sales'} {m}" for m in months),
    ]
    return await _file(format, lang, "Activity", headers, rows)


@router.get("/changes", response_model=ChangesReport)
async def changes_report(
    request: Request, _: PlatformAdminDep, format: FileFormat = "json", lang: Lang = "en"
):
    async with _pool(request).acquire() as conn:
        changes = await conn.fetch(_CHANGES_SQL, CHANGES_SHOWN)
    report = ChangesReport(changes=[dict(r) for r in changes])
    if format == "json":
        return report
    rows = [
        [c.code, c.from_status, c.to_status, c.at.astimezone(SHOP_TZ).strftime("%d-%m-%Y %H:%M"), c.by]
        for c in report.changes
    ]
    return await _file(format, lang, "Changes", ["Code", "From", "To", "Date", "By"], rows)
