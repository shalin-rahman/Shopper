"""The change log screen (U12). Read only: rows are written by database triggers."""

from __future__ import annotations

import json
from datetime import date, datetime, time, timedelta
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Query

from core.clock import SHOP_TZ
from core.dependencies import AdminDep
from core.tenant_context import TenantCtxDep
from schemas.audit import AuditChange, AuditEntry, AuditKind, AuditPage

router = APIRouter(prefix="/v1/tenant/audit", tags=["audit"])

PAGE = 25

_PAYMENT_TABLES = (
    "payments", "invoice_settlements", "invoice_advances", "payment_refunds", "invoice_refunds",
    "customer_collections", "supplier_payments", "expenses", "account_transfers",
)

# v is the row after the change, or the deleted row.
_KINDS: dict[str, str] = {
    "price": (
        "a.table_name IN ('tenant_data.products', 'tenant_data.product_packs') AND a.action = 'UPDATE' AND ("
        "a.old_values -> 'sell_price' IS DISTINCT FROM a.new_values -> 'sell_price' OR "
        "a.old_values -> 'buy_price' IS DISTINCT FROM a.new_values -> 'buy_price' OR "
        "a.old_values -> 'price' IS DISTINCT FROM a.new_values -> 'price')"
    ),
    "stock": "a.table_name = 'tenant_data.stock_transactions'",
    "payment": "a.table_name IN (" + ", ".join(f"'tenant_data.{t}'" for t in _PAYMENT_TABLES) + ")",
    "cancelled": "a.table_name = 'tenant_data.invoices' AND a.new_values ->> 'status' = 'cancelled'",
    "staff": "a.table_name = 'tenant_data.staff'",
    "party": "a.table_name IN ('tenant_data.customers', 'tenant_data.suppliers')",
    "settings": (
        "a.table_name IN ('platform.tenant_settings', 'platform.tenants', 'tenant_data.branches', "
        "'tenant_data.product_categories', 'tenant_data.expense_categories')"
    ),
}

# What a sale writes by itself. Shown only when asked for.
_SALE_ROWS = (
    "(a.table_name = 'tenant_data.ledger_entries'"
    " OR (a.table_name = 'tenant_data.stock_transactions' AND a.new_values ->> 'reference_type' = 'sale')"
    " OR (a.table_name = 'tenant_data.invoice_settlements' AND a.action = 'INSERT'"
    " AND a.new_values ->> 'source' = 'pos'))"
)

# A product row a sale touched only to move its stock or average cost.
_UNCHANGED = (
    "a.action = 'UPDATE' AND a.table_name = 'tenant_data.products' AND "
    "(a.old_values - '{stock_quantity,wac_cost,updated_at}'::text[]) = "
    "(a.new_values - '{stock_quantity,wac_cost,updated_at}'::text[])"
)

# Rows written before staff names were kept all say 'system': those older than the shop's
# first named row.
_ROWS = """
    WITH first_named AS (
        SELECT min(changed_at) AS at FROM tenant_data.audit_log
        WHERE tenant_id = $1 AND changed_by <> 'system' AND table_name <> 'platform.tenants'
    )
    SELECT a.id, a.changed_at, a.table_name, a.action, a.old_values, a.new_values, a.changed_by,
           actor.full_name AS actor_name,
           COALESCE(a.changed_by, '') = '' OR (a.changed_by = 'system'
               AND a.changed_at < COALESCE(f.at, 'infinity')) AS not_recorded,
           NULLIF(concat_ws(' · ',
               v.row ->> 'sku', v.row ->> 'invoice_no', i.invoice_no, v.row ->> 'po_no',
               COALESCE(v.row ->> 'full_name', v.row ->> 'username', v.row ->> 'name_en', v.row ->> 'name'),
               p.sku, p.name_en, c.name_en, s.name_en), '') AS subject
    FROM tenant_data.audit_log a
    CROSS JOIN first_named f
    CROSS JOIN LATERAL (SELECT COALESCE(a.new_values, a.old_values) AS row) v
    LEFT JOIN tenant_data.staff actor ON actor.id::text = a.changed_by
    LEFT JOIN tenant_data.products p ON p.id = (v.row ->> 'product_id')::uuid
    LEFT JOIN tenant_data.invoices i ON i.id = (v.row ->> 'invoice_id')::uuid
    LEFT JOIN tenant_data.customers c ON c.id = (v.row ->> 'customer_id')::uuid
    LEFT JOIN tenant_data.suppliers s ON s.id = (v.row ->> 'supplier_id')::uuid
    WHERE a.tenant_id = $1
"""

# Values in a row that are ids of something with a name.
_NAMES = """
    SELECT id, name AS label FROM tenant_data.branches WHERE id = ANY($1::uuid[])
    UNION ALL SELECT id, COALESCE(full_name, username) FROM tenant_data.staff WHERE id = ANY($1::uuid[])
    UNION ALL SELECT id, name_en FROM tenant_data.customers WHERE id = ANY($1::uuid[])
    UNION ALL SELECT id, name_en FROM tenant_data.suppliers WHERE id = ANY($1::uuid[])
    UNION ALL SELECT id, name_en FROM tenant_data.products WHERE id = ANY($1::uuid[])
    UNION ALL SELECT id, name_en FROM tenant_data.product_categories WHERE id = ANY($1::uuid[])
    UNION ALL SELECT id, name_en FROM tenant_data.expense_categories WHERE id = ANY($1::uuid[])
    UNION ALL SELECT id, name_en FROM tenant_data.accounts WHERE id = ANY($1::uuid[])
"""

_HIDDEN = {"id", "tenant_id", "created_at", "updated_at", "request_id", "create_request_id"}


def _json(text: str | None) -> dict[str, Any]:
    # Amounts stay as written, not as floats.
    return json.loads(text, parse_float=str) if text else {}


def _as_id(value: Any) -> UUID | None:
    if not isinstance(value, str) or len(value) != 36:
        return None
    try:
        return UUID(value)
    except ValueError:
        return None


def _changed(old: dict, new: dict) -> list[tuple[str, Any, Any]]:
    keys = [k for k in {**old, **new} if k not in _HIDDEN]
    if old and new:
        keys = [k for k in keys if k == "secrets_changed" or old.get(k) != new.get(k)]
    return [(k, old.get(k), new.get(k)) for k in sorted(keys)
            if old.get(k) not in (None, "") or new.get(k) not in (None, "")]


def _text(value: Any, names: dict[UUID, str]) -> str | None:
    if value is None:
        return None
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False)
    # An id nobody can read is not shown.
    uid = _as_id(value)
    return names.get(uid) if uid else str(value)


@router.get("", response_model=AuditPage)
async def change_log(
    ctx: TenantCtxDep,
    _auth: AdminDep,
    staff_id: UUID | None = None,
    kind: AuditKind | None = None,
    q: str = Query("", max_length=100),
    date_from: date | None = None,
    date_to: date | None = None,
    sales: bool = False,
    offset: int = Query(0, ge=0),
    limit: int = Query(PAGE, ge=1, le=100),
):
    """Who changed what, newest first. The sale and ledger rows are left out unless `sales`."""
    args: list[Any] = [ctx.tenant_id]
    where = [f"NOT ({_UNCHANGED})"]

    def arg(value: Any) -> str:
        args.append(value)
        return f"${len(args)}"

    if kind:
        where.append(_KINDS[kind])
    if not sales:
        where.append(f"NOT {_SALE_ROWS}")
    if staff_id:
        where.append(f"a.changed_by = {arg(str(staff_id))}")
    if date_from:
        where.append(f"a.changed_at >= {arg(datetime.combine(date_from, time(), SHOP_TZ))}")
    if date_to:
        where.append(f"a.changed_at < {arg(datetime.combine(date_to, time(), SHOP_TZ) + timedelta(days=1))}")
    sql = _ROWS + "".join(f" AND {part}" for part in where)
    if q.strip():
        sql = f"SELECT * FROM ({sql}) t WHERE strpos(lower(t.subject), lower({arg(q.strip())})) > 0"

    async with ctx.transaction() as conn:
        total = await conn.fetchval(f"SELECT count(*) FROM ({sql}) n", *args)
        rows = await conn.fetch(
            f"{sql} ORDER BY changed_at DESC, id DESC LIMIT {int(limit)} OFFSET {int(offset)}", *args
        )
        changes = [_changed(_json(r["old_values"]), _json(r["new_values"])) for r in rows]
        ids = {uid for row in changes for _, old, new in row for v in (old, new) if (uid := _as_id(v))}
        names = {r["id"]: r["label"] for r in await conn.fetch(_NAMES, list(ids))} if ids else {}

    items = []
    for row, fields in zip(rows, changes, strict=True):
        if row["actor_name"] is not None:
            actor_type, actor = "staff", row["actor_name"]
        elif row["not_recorded"]:
            actor_type, actor = "not_recorded", None
        elif row["changed_by"] == "system":
            actor_type, actor = "system", None
        else:
            actor_type, actor = "other", row["changed_by"]
        shown = [AuditChange(field=f, old=_text(o, names), new=_text(n, names)) for f, o, n in fields]
        items.append(AuditEntry(
            id=row["id"], changed_at=row["changed_at"], actor_type=actor_type, actor_name=actor,
            table=row["table_name"].split(".", 1)[-1], action=row["action"], subject=row["subject"],
            changes=[c for c in shown if c.old is not None or c.new is not None],
        ))
    return AuditPage(total=total, items=items)
