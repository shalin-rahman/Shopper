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
UNIT = Decimal("0.0001")
# A journal's kind, and the kind of the stock movements made with it.
MOVEMENTS = {"sale": "sale", "sale_cancel": "sale_cancel", "credit_note": "return"}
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


def shares(amount: Decimal, weights: list[Decimal]) -> list[Decimal]:
    """`amount` in parts that follow the weights and add up to it exactly."""
    if not sum(weights):
        weights = [Decimal(1)] * len(weights)
    total, running, given, out = sum(weights), ZERO, ZERO, []
    for weight in weights:
        running += weight
        upto = (amount * running / total).quantize(UNIT)
        out.append(upto - given)
        given = upto
    return out


async def _lines(conn, events) -> dict:
    """The lines of each event: (kind, reference_id) to rows."""
    sales = list({e["reference_id"] for e in events if e["kind"] != "credit_note"})
    notes = list({e["reference_id"] for e in events if e["kind"] == "credit_note"})
    found = defaultdict(list)
    for row in await conn.fetch(
        "SELECT invoice_id AS ref, product_id, qty, line_total - vat_amount AS net, vat_amount AS vat"
        " FROM tenant_data.invoice_lines WHERE invoice_id = ANY($1::uuid[]) ORDER BY id", sales,
    ):
        for kind in ("sale", "sale_cancel"):
            found[kind, row["ref"]].append(row)
    for row in await conn.fetch(
        "SELECT credit_note_id AS ref, product_id, qty, total_amount - vat_amount AS net, vat_amount AS vat"
        " FROM tenant_data.credit_note_lines WHERE credit_note_id = ANY($1::uuid[]) ORDER BY id", notes,
    ):
        found["credit_note", row["ref"]].append(row)
    return found


async def _costs(conn, events) -> dict:
    """What each product of each event cost: (movement kind, reference_id, product_id) to amount."""
    rows = await conn.fetch(
        "SELECT reference_type, reference_id, product_id, ABS(SUM(quantity * unit_cost)) AS cost"
        " FROM tenant_data.stock_transactions WHERE reference_id = ANY($1::uuid[])"
        " AND reference_type IN ('sale', 'sale_cancel', 'return') GROUP BY 1, 2, 3",
        list({e["reference_id"] for e in events}),
    )
    return {(r["reference_type"], r["reference_id"], r["product_id"]): r["cost"] or ZERO for r in rows}


def _split_by_lines(event, lines, costs) -> list[dict]:
    """One part of the event for each line, with its quantity."""
    if not lines:
        return [{"product_id": None, "quantity": ZERO, **_figures(event)}]
    sold = defaultdict(Decimal)
    for line in lines:
        sold[line["product_id"]] += line["qty"]
    weights = {
        "net_sales": [line["net"] for line in lines],
        "vat": [line["vat"] for line in lines],
        "cost": [
            costs.get((MOVEMENTS[event["kind"]], event["reference_id"], line["product_id"]), ZERO)
            * line["qty"] / sold[line["product_id"]]
            for line in lines
        ],
    }
    parts = {name: shares(event[name], weights[name]) for name in weights}
    sign = 1 if event["kind"] == "sale" else -1
    return [
        {
            "product_id": line["product_id"], "quantity": sign * line["qty"],
            **{name: parts[name][n] for name in parts},
            "returns": -parts["net_sales"][n] if event["kind"] == "credit_note" else ZERO,
        }
        for n, line in enumerate(lines)
    ]


def _figures(event) -> dict:
    return {
        "net_sales": event["net_sales"], "vat": event["vat"], "cost": event["cost"],
        "returns": -event["net_sales"] if event["kind"] == "credit_note" else ZERO,
    }


async def _invoice_of(conn, events) -> dict:
    """The invoice behind each event."""
    notes = await conn.fetch(
        "SELECT id, invoice_id FROM tenant_data.credit_notes WHERE id = ANY($1::uuid[])",
        [e["reference_id"] for e in events if e["kind"] == "credit_note"],
    )
    of = {e["reference_id"]: e["reference_id"] for e in events if e["kind"] != "credit_note"}
    of.update({n["id"]: n["invoice_id"] for n in notes})
    return of


async def _paid_by(conn, invoice_ids) -> dict:
    """How each invoice was paid when it was sold: invoice to {method: weight}. The rest of it is "due".

    Later collections are left out, so a day's figures do not move when an old due is paid.
    """
    totals = {r["id"]: r["total"] for r in await conn.fetch(
        "SELECT reference_id AS id, SUM(debit - credit) AS total FROM tenant_data.ledger_entries"
        " WHERE reference_type = 'sale' AND account_code = '1100' AND reference_id = ANY($1::uuid[])"
        " GROUP BY 1", invoice_ids)}
    paid = defaultdict(lambda: defaultdict(Decimal))
    for row in await conn.fetch(
        "SELECT invoice_id, payment_method, amount FROM tenant_data.invoice_settlements"
        " WHERE invoice_id = ANY($1::uuid[]) AND source <> 'collection' AND status = 'completed'"
        " UNION ALL SELECT invoice_id, gateway, amount FROM tenant_data.payments"
        " WHERE invoice_id = ANY($1::uuid[]) AND status = 'completed'", invoice_ids,
    ):
        paid[row["invoice_id"]][row["payment_method"]] += row["amount"]
    for invoice in invoice_ids:
        due = totals.get(invoice, ZERO) - sum(paid[invoice].values())
        if due > 0 or not paid[invoice]:
            paid[invoice]["due"] += max(due, ZERO)
    return paid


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


async def _keys(conn, by: str, parts: list[dict]) -> None:
    """Put each part's group on it."""
    if by == "product":
        for part in parts:
            part["key"] = part["product_id"]
    elif by in ("category", "brand"):
        column = "category_id" if by == "category" else "NULLIF(BTRIM(brand), '')"
        of = dict(await conn.fetch(
            f"SELECT id, {column} FROM tenant_data.products WHERE id = ANY($1::uuid[])",
            list({p["product_id"] for p in parts if p["product_id"]})))
        for part in parts:
            part["key"] = of.get(part["product_id"])
    elif by in ("cashier", "salesperson"):
        column = "created_by" if by == "cashier" else "salesperson_id"
        of = dict(await conn.fetch(
            f"SELECT id, {column} FROM tenant_data.invoices WHERE id = ANY($1::uuid[])",
            list({p["invoice_id"] for p in parts})))
        for part in parts:
            part["key"] = of.get(part["invoice_id"])
    elif by == "branch":
        for part in parts:
            part["key"] = part["branch_id"]


async def sales_by(conn, by: str, date_from: date, date_to: date, branch_id: UUID | None) -> tuple[list, dict]:
    """The rows of one breakdown, biggest first, and their totals."""
    events = await conn.fetch(_EVENTS, date_from, date_to, branch_id)
    of = await _invoice_of(conn, events)
    parts = []
    if by == "method":
        paid = await _paid_by(conn, list(set(of.values())))
        for event in events:
            methods = paid[of[event["reference_id"]]]
            figures = _figures(event)
            split = {name: shares(figures[name], list(methods.values())) for name in FIGURES}
            parts += [
                {"key": method, "quantity": None, **{name: split[name][n] for name in FIGURES}}
                for n, method in enumerate(methods)
            ]
    else:
        lines, costs = await _lines(conn, events), await _costs(conn, events)
        for event in events:
            for part in _split_by_lines(event, lines[event["kind"], event["reference_id"]], costs):
                parts.append({**part, "invoice_id": of[event["reference_id"]], "branch_id": event["branch_id"]})
        await _keys(conn, by, parts)

    rows: dict = {}
    for part in parts:
        row = rows.setdefault(part["key"], {name: ZERO for name in FIGURES} | {"quantity": part["quantity"] and ZERO})
        for name in FIGURES:
            row[name] += part[name]
        if part["quantity"] is not None:
            row["quantity"] += part["quantity"]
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
