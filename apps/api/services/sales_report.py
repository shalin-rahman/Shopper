"""Sales broken down, and dues by age (U9).

The sales figures start from the journals that post to sales income (4000), so they always add up to the books:
a sale or a return counts on its entry date, and a cancelled invoice counts back on the day it was cancelled.
An invoice's amount is shared over its lines (and over the ways it was paid) without losing a paisa.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import date
from decimal import Decimal
from uuid import UUID

from services.party import _paper_day, CUSTOMER

ZERO = Decimal(0)
FIGURES = ("net_sales", "vat", "cost", "returns")

# $3 is a branch or null. Rows without a branch belong to the main one.
IN_BRANCH = "($3::uuid IS NULL OR COALESCE({}, (SELECT id FROM tenant_data.branches WHERE is_main)) = $3)"

_EVENTS = f"""
    SELECT l.reference_type AS kind, l.reference_id, l.entry_date,
           COALESCE(l.branch_id, (SELECT id FROM tenant_data.branches WHERE is_main)) AS branch_id,
           COALESCE(SUM(l.credit - l.debit) FILTER (WHERE l.account_code = '4000'), 0) AS net_sales,
           COALESCE(SUM(l.credit - l.debit) FILTER (WHERE l.account_code = '2200'), 0) AS vat,
           COALESCE(SUM(l.debit - l.credit) FILTER (WHERE l.account_code = '5000'), 0) AS cost
    FROM tenant_data.ledger_entries l
    WHERE l.reference_type IN ('sale', 'sale_cancel', 'credit_note')
      AND l.entry_date BETWEEN $1 AND $2 AND {IN_BRANCH.format("l.branch_id")}
    GROUP BY 1, 2, 3, 4
"""


# The events of the range, each with its own number and the invoice behind it.
_NUMBERED = f"""
    e AS MATERIALIZED (
        SELECT row_number() OVER () AS n, v.*, COALESCE(c.invoice_id, v.reference_id) AS invoice_id
        FROM ({_EVENTS}) v
        LEFT JOIN tenant_data.credit_notes c ON v.kind = 'credit_note' AND c.id = v.reference_id
    )
"""

# One part of each event for each line, weighted by the line's amount, VAT and cost.
_BY_LINE = """
    l AS (
        SELECT invoice_id AS ref, false AS note, id, product_id, qty, line_total - vat_amount AS net, vat_amount AS vat
        FROM tenant_data.invoice_lines
        WHERE invoice_id IN (SELECT reference_id FROM e WHERE kind <> 'credit_note')
        UNION ALL
        SELECT credit_note_id, true, id, product_id, qty, total_amount - vat_amount, vat_amount
        FROM tenant_data.credit_note_lines
        WHERE credit_note_id IN (SELECT reference_id FROM e WHERE kind = 'credit_note')
    ),
    c AS (
        SELECT reference_type, reference_id, product_id, ABS(SUM(quantity * unit_cost)) AS cost
        FROM tenant_data.stock_transactions
        WHERE reference_id IN (SELECT reference_id FROM e) AND reference_type IN ('sale', 'sale_cancel', 'return')
        GROUP BY 1, 2, 3
    ),
    w AS (
        SELECT e.n, l.id AS ord, l.product_id AS item, l.net AS w_net_sales, l.vat AS w_vat,
               c.cost * l.qty / NULLIF(SUM(l.qty) OVER (PARTITION BY e.n, l.product_id), 0) AS w_cost,
               CASE WHEN e.kind = 'sale' THEN l.qty ELSE -l.qty END AS quantity
        FROM e
        LEFT JOIN l ON l.ref = e.reference_id AND l.note = (e.kind = 'credit_note')
        LEFT JOIN c ON c.reference_id = e.reference_id AND c.product_id = l.product_id
            AND c.reference_type = CASE e.kind WHEN 'credit_note' THEN 'return' ELSE e.kind END
    )
"""

# One part of each event for each way its invoice was paid when it was sold; the rest of it is "due".
# Later collections are left out, so a day's figures do not move when an old due is paid.
_BY_METHOD = """
    paid AS (
        SELECT invoice_id, method, SUM(amount) AS amount
        FROM (
            SELECT invoice_id, payment_method AS method, amount FROM tenant_data.invoice_settlements
            WHERE invoice_id IN (SELECT invoice_id FROM e) AND source <> 'collection' AND status = 'completed'
            UNION ALL
            SELECT invoice_id, gateway, amount FROM tenant_data.payments
            WHERE invoice_id IN (SELECT invoice_id FROM e) AND status = 'completed'
        ) p
        GROUP BY 1, 2
    ),
    owed AS (
        SELECT reference_id AS invoice_id, SUM(debit - credit) AS total FROM tenant_data.ledger_entries
        WHERE reference_type = 'sale' AND account_code = '1100'
          AND reference_id IN (SELECT invoice_id FROM e)
        GROUP BY 1
    ),
    ways AS (
        SELECT invoice_id, method, SUM(amount) AS amount
        FROM (
            SELECT invoice_id, method, amount FROM paid
            UNION ALL
            SELECT i.invoice_id, 'due', GREATEST(COALESCE(o.total, 0) - COALESCE(s.amount, 0), 0)
            FROM (SELECT DISTINCT invoice_id FROM e) i
            LEFT JOIN owed o USING (invoice_id)
            LEFT JOIN (SELECT invoice_id, SUM(amount) AS amount FROM paid GROUP BY 1) s USING (invoice_id)
            WHERE s.invoice_id IS NULL OR COALESCE(o.total, 0) > s.amount
        ) u
        GROUP BY 1, 2
    ),
    w AS (
        SELECT e.n, ways.method AS ord, ways.method AS item, amount AS w_net_sales, amount AS w_vat,
               amount AS w_cost, NULL::numeric AS quantity
        FROM e JOIN ways USING (invoice_id)
    )
"""

_SHARED = ("net_sales", "vat", "cost")


def _sharing_query(by: str) -> str:
    """Each event's figures shared over its parts by weight, adding up to them exactly, then added up by group.

    A part gets the rounded share up to and including it, less the one before it. Parts that weigh nothing
    together share equally.
    """
    totals = ", ".join(f"SUM(w_{f}) OVER (PARTITION BY n) AS t_{f}" for f in _SHARED)
    effective = ", ".join(
        f"CASE WHEN COALESCE(t_{f}, 0) = 0 THEN 1 ELSE COALESCE(w_{f}, 0) END AS e_{f},"
        f" CASE WHEN COALESCE(t_{f}, 0) = 0 THEN parts ELSE t_{f} END AS d_{f}" for f in _SHARED)
    running = ", ".join(f"SUM(e_{f}) OVER (PARTITION BY n ORDER BY ord) AS r_{f}" for f in _SHARED)
    part = ", ".join(
        f"ROUND(e.{f} * s.r_{f} / s.d_{f}, 4) - ROUND(e.{f} * (s.r_{f} - s.e_{f}) / s.d_{f}, 4) AS {f}"
        for f in _SHARED)
    key, join = _GROUPS[by]
    return f"""
        WITH {_NUMBERED}, {_BY_METHOD if by == "method" else _BY_LINE},
        a AS (SELECT w.*, COUNT(*) OVER (PARTITION BY n) AS parts, {totals} FROM w),
        b AS (SELECT n, ord, item, quantity, {effective} FROM a),
        s AS (SELECT b.*, {running} FROM b),
        f AS (SELECT e.kind, e.invoice_id, e.branch_id, s.item, s.quantity, {part} FROM s JOIN e USING (n))
        SELECT {key} AS key, {"NULL" if by == "method" else "SUM(COALESCE(f.quantity, 0))"} AS quantity,
               SUM(f.net_sales) AS net_sales, SUM(f.vat) AS vat, SUM(f.cost) AS cost,
               SUM(CASE WHEN f.kind = 'credit_note' THEN -f.net_sales ELSE 0 END) AS returns
        FROM f {join}
        GROUP BY 1 ORDER BY 1
    """


_PRODUCT = "LEFT JOIN tenant_data.products p ON p.id = f.item"
_INVOICE = "LEFT JOIN tenant_data.invoices i ON i.id = f.invoice_id"
# Dimension: (the group of a part, what to join for it).
_GROUPS = {
    "product": ("f.item", ""),
    "category": ("p.category_id", _PRODUCT),
    "brand": ("NULLIF(BTRIM(p.brand), '')", _PRODUCT),
    "cashier": ("i.created_by", _INVOICE),
    "salesperson": ("i.salesperson_id", _INVOICE),
    "branch": ("f.branch_id", ""),
    "method": ("f.item", ""),
}


# Dimension: (key of a part, SQL that names the keys).
_NAMES = {
    "product": "SELECT id AS key, name_en AS name, name_bn FROM tenant_data.products WHERE id = ANY($1::uuid[])",
    "category": "SELECT id AS key, name_en AS name, name_bn FROM tenant_data.product_categories"
                " WHERE id = ANY($1::uuid[])",
    "cashier": "SELECT id AS key, COALESCE(NULLIF(full_name, ''), username) AS name, NULL AS name_bn"
               " FROM tenant_data.staff WHERE id = ANY($1::uuid[])",
    "salesperson": "SELECT id AS key, COALESCE(NULLIF(full_name, ''), username) AS name, NULL AS name_bn"
                   " FROM tenant_data.staff WHERE id = ANY($1::uuid[])",
    "branch": "SELECT id AS key, name, NULL AS name_bn FROM tenant_data.branches WHERE id = ANY($1::uuid[])",
}


async def sales_by(conn, by: str, date_from: date, date_to: date, branch_id: UUID | None) -> tuple[list, dict]:
    """The rows of one breakdown, biggest first, and their totals. The database adds them up: a long range
    has too many lines to share out here."""
    async with conn.transaction():
        # The server's default sorts a long range on disk, which takes twice as long.
        await conn.execute("SET LOCAL work_mem = '32MB'; SET LOCAL jit = off")
        found = await conn.fetch(_sharing_query(by), date_from, date_to, branch_id)
    rows = {r["key"]: dict(r) for r in found}
    for row in rows.values():
        del row["key"]
    names = {}
    if by in _NAMES:
        names = {r["key"]: r for r in await conn.fetch(_NAMES[by], [key for key in rows if key])}
    out = []
    for key, row in rows.items():
        named = names.get(key)
        out.append({
            "key": None if key is None else str(key),
            "name": named["name"] if named else (None if by in _NAMES or key is None else str(key)),
            "name_bn": named["name_bn"] if named else None,
            "profit": row["net_sales"] - row["cost"], **row,
        })
    out.sort(key=lambda r: (-r["net_sales"], r["name"] or ""))
    totals = {name: sum((r[name] for r in out), ZERO) for name in (*FIGURES, "profit")}
    totals["quantity"] = None if by == "method" else sum((r["quantity"] for r in out), ZERO)
    return out, totals


async def daily_income(conn, date_from: date, date_to: date, branch_id: UUID | None) -> dict:
    """Net sales and cost of goods sold of each day, as in the books."""
    days = defaultdict(lambda: [ZERO, ZERO])
    for event in await conn.fetch(_EVENTS, date_from, date_to, branch_id):
        days[event["entry_date"]][0] += event["net_sales"]
        days[event["entry_date"]][1] += event["cost"]
    return days


BUCKETS = ("d0_30", "d31_60", "d61_90", "d90_plus")

# What customers owe on each invoice, opening dues included. Money not tied to an invoice pays the oldest first.
_AGES = f"""
    WITH papers AS (
        SELECT d.customer_id, d.balance_due, {CUSTOMER.net} AS net, d.id, d.created_at, d.branch_id,
               {_paper_day(CUSTOMER, "d")} AS day
        FROM tenant_data.invoices d
        WHERE d.customer_id IS NOT NULL AND {CUSTOMER.owed}
    ),
    loose AS (SELECT party_id AS customer_id, SUM(amount) AS amount FROM ({CUSTOMER.loose}) l GROUP BY 1),
    running AS (
        SELECT p.*, SUM(balance_due) OVER (PARTITION BY customer_id ORDER BY created_at, id) AS so_far,
               SUM(balance_due - net) OVER (PARTITION BY customer_id) + COALESCE(l.amount, 0) AS to_take
        FROM papers p LEFT JOIN loose l USING (customer_id)
    )
    SELECT r.customer_id, c.name_en, c.name_bn, c.phone, r.day, r.branch_id,
           LEAST(GREATEST(r.so_far - r.to_take, 0), r.balance_due) AS due
    FROM running r JOIN tenant_data.customers c ON c.id = r.customer_id
    WHERE r.balance_due > 0
"""


async def due_ages(conn, today: date, branch_id: UUID | None) -> tuple[list, dict]:
    """What each customer owes now, by how long ago its invoices were made."""
    rows: dict = {}
    for paper in await conn.fetch(f"SELECT * FROM ({_AGES}) a WHERE {IN_BRANCH.replace('$3', '$1').format('a.branch_id')}",
                                  branch_id):
        if round(paper["due"], 2) <= 0:
            continue
        row = rows.setdefault(paper["customer_id"], {
            "customer_id": str(paper["customer_id"]), "name": paper["name_en"], "name_bn": paper["name_bn"],
            "phone": paper["phone"], **{bucket: ZERO for bucket in (*BUCKETS, "total")},
        })
        age = (today - paper["day"]).days
        row[BUCKETS[0 if age <= 30 else 1 if age <= 60 else 2 if age <= 90 else 3]] += paper["due"]
        row["total"] += paper["due"]
    out = sorted(rows.values(), key=lambda r: (-r["total"], r["name"] or ""))
    return out, {name: sum((r[name] for r in out), ZERO) for name in (*BUCKETS, "total")}
