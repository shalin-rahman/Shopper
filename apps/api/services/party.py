"""What customers owe the shop and the shop owes suppliers: dues, credit limits, opening dues, statements.

An amount above zero is owed by the customer, or to the supplier. Below zero it is the other way round.
What is owed follows "Shared rules" in the master plan, never the sum of balance_due.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from uuid import UUID, uuid4

import asyncpg
from fastapi import HTTPException

from core.clock import shop_today
from services.buyer import customer_as_buyer, store_buyer
from services.ledger import EQUITY, PAYABLE, RECEIVABLE, ZERO, post, signed_line
from services.payment_settlement import request_id_used


@dataclass(frozen=True)
class Party:
    """Where one kind of party keeps its papers. The names are ours, so they may stand in SQL."""

    name: str
    table: str
    papers: str
    party_id: str
    paper_no: str
    # A paper that is owed, the reference type of the journal that made it so, and money not tied to one paper.
    owed: str
    journal: str
    net: str
    # What is still to pay on the paper itself.
    due: str
    loose: str


CUSTOMER = Party(
    name="Customer", table="customers", papers="invoices", party_id="customer_id", paper_no="invoice_no",
    owed="d.status NOT IN ('draft', 'cancelled')", journal="sale", net="d.total_amount - d.amount_paid",
    due="d.balance_due",
    # The part of the collections that is not on an invoice.
    loose="""
        SELECT customer_id AS party_id, amount FROM tenant_data.customer_collections WHERE voided_at IS NULL
        UNION ALL
        SELECT c.customer_id, -s.amount FROM tenant_data.invoice_settlements s
        JOIN tenant_data.customer_collections c ON c.id = s.collection_id
        WHERE s.status = 'completed'
    """,
)
SUPPLIER = Party(
    name="Supplier", table="suppliers", papers="purchase_orders", party_id="supplier_id", paper_no="po_no",
    owed="d.status IN ('received', 'partially_received')", journal="purchase",
    # Of an order that came in part, only the goods that are here.
    net="COALESCE(d.received_total, d.total_amount)",
    due="LEAST(d.balance_due, GREATEST(COALESCE(d.received_total, d.total_amount) - d.amount_paid, 0))",
    loose="SELECT supplier_id AS party_id, amount FROM tenant_data.supplier_payments WHERE voided_at IS NULL",
)


def _paper_day(party: Party, paper: str) -> str:
    """The day it was issued or received, as in the books. Papers from before the ledger have only their own date."""
    return f"""COALESCE((
        SELECT MIN(l.entry_date) FROM tenant_data.ledger_entries l
        WHERE l.reference_type = '{party.journal}' AND l.reference_id = {paper}.id), {paper}.created_at::date)"""


def _dues_sql(party: Party) -> str:
    """$1: one party, or null for all. Money not tied to a paper pays the oldest first."""
    return f"""
        WITH papers AS (
            SELECT d.{party.party_id} AS party_id, d.id, d.created_at, {party.due} AS balance_due, {party.net} AS net,
                   d.is_opening, d.total_amount
            FROM tenant_data.{party.papers} d
            WHERE d.{party.party_id} IS NOT NULL AND {party.owed} AND ($1::uuid IS NULL OR d.{party.party_id} = $1)
        ),
        totals AS (
            SELECT party_id, SUM(amount) AS total_due FROM (
                SELECT party_id, net AS amount FROM papers
                UNION ALL
                SELECT party_id, -amount FROM ({party.loose}) loose WHERE $1::uuid IS NULL OR party_id = $1
            ) parts GROUP BY party_id
        ),
        running AS (
            SELECT *, SUM(balance_due) OVER (PARTITION BY party_id ORDER BY created_at, id) AS so_far,
                   SUM(balance_due) OVER (PARTITION BY party_id) AS all_due
            FROM papers
        ),
        oldest AS (
            SELECT DISTINCT ON (r.party_id) r.party_id, r.id, r.created_at
            FROM running r JOIN totals t USING (party_id)
            WHERE r.balance_due > 0 AND ROUND(r.so_far - (r.all_due - t.total_due), 2) > 0
            ORDER BY r.party_id, r.created_at, r.id
        )
        SELECT p.*, COALESCE(t.total_due, 0) AS total_due, {_paper_day(party, "o")} AS oldest_due_date,
               COALESCE(n.total_amount, 0) AS opening_due, n.created_at::date AS opening_as_of
        FROM tenant_data.{party.table} p
        LEFT JOIN totals t ON t.party_id = p.id
        LEFT JOIN oldest o ON o.party_id = p.id
        LEFT JOIN papers n ON n.party_id = p.id AND n.is_opening
        WHERE $1::uuid IS NULL OR p.id = $1
    """


_DUES_SQL = {party: _dues_sql(party) for party in (CUSTOMER, SUPPLIER)}


def dues_query(party: Party) -> str:
    """Every party with its dues, to filter and page. $1 is null."""
    return _dues_sql(party)


async def parties_with_dues(conn, party: Party, order_by: str) -> list[asyncpg.Record]:
    return await conn.fetch(f"{_DUES_SQL[party]} ORDER BY p.{order_by}", None)


async def party_with_dues(conn, party: Party, party_id: UUID) -> asyncpg.Record:
    row = await conn.fetchrow(_DUES_SQL[party], party_id)
    if row is None:
        raise HTTPException(status_code=404, detail=f"{party.name} not found")
    return row


# Credit limits.


async def lock_customers(conn, customer_ids) -> set[UUID]:
    """Sales on credit to one customer take turns. Call it after the invoice lock and before lock_products."""
    if not customer_ids:
        return set()
    rows = await conn.fetch(
        "SELECT id FROM tenant_data.customers WHERE id = ANY($1::uuid[]) ORDER BY id FOR NO KEY UPDATE",
        sorted(set(customer_ids)),
    )
    return {row["id"] for row in rows}


async def credit_exceeded(conn, customer_id: UUID, unpaid: Decimal) -> dict | None:
    """The figures when owing `unpaid` more takes the customer above their limit, else None.

    The caller holds the customer's lock. Migration 052 says which limit counts.
    """
    limit = await conn.fetchval(
        """
        SELECT CASE WHEN NOT c.credit_allowed THEN 0
                    WHEN c.credit_unlimited THEN NULL
                    ELSE COALESCE(c.credit_limit, s.default_credit_limit) END
        FROM tenant_data.customers c
        LEFT JOIN platform.tenant_settings s ON s.tenant_id = c.tenant_id
        WHERE c.id = $1
        """,
        customer_id,
    )
    if limit is None:
        return None
    owed = (await party_with_dues(conn, CUSTOMER, customer_id))["total_due"]
    if round(owed + unpaid, 2) <= limit:
        return None
    return {"owed": f"{owed:.2f}", "unpaid": f"{unpaid:.2f}", "limit": f"{limit:.2f}"}


# Opening dues.


async def set_opening_due(ctx, party: Party, party_id: UUID, body, auth, branch) -> asyncpg.Record:
    """Set what was owed before the shop used Shopper, and answer the party with its dues."""
    try:
        async with ctx.transaction() as conn:
            await write_opening_due(conn, ctx, party, party_id, body, branch, UUID(str(auth["uid"])))
            return await party_with_dues(conn, party, party_id)
    except asyncpg.exceptions.UniqueViolationError:
        # The same id was sent for another customer or supplier.
        raise request_id_used()


async def write_opening_due(conn, ctx, party: Party, party_id: UUID, body, branch, uid: UUID) -> None:
    """Sent again with another amount or day, the due is corrected, not added to.

    The books get only the change, against Equity (3000), on the day the due is from.
    """
    find = f"SELECT * FROM tenant_data.{party.papers} WHERE {party.party_id} = $1 AND is_opening"
    # The paper before the party, as in a supplier payment.
    locked = await conn.fetchrow(f"{find} FOR UPDATE", party_id)
    if not await conn.fetchval(
        f"SELECT id FROM tenant_data.{party.table} WHERE id = $1 FOR NO KEY UPDATE", party_id
    ):
        raise HTTPException(status_code=404, detail=f"{party.name} not found")
    old = await conn.fetchrow(find, party_id)

    day = body.as_of or shop_today()
    old_day = old and await conn.fetchval("SELECT $1::timestamptz::date", old["created_at"])
    if old and old["opening_request_id"] == body.request_id:
        if (old["total_amount"], old_day) != (body.amount, day):
            raise request_id_used()
        return
    before = old["total_amount"] if old else ZERO
    if body.previous != before or (old and not locked):
        raise HTTPException(status_code=409, detail="The opening due was changed meanwhile. Load the page again")
    if old and body.amount < old["amount_paid"]:
        raise HTTPException(status_code=409, detail=f"{old['amount_paid']:.2f} of the opening due is already paid")
    if not old and not body.amount:
        return

    paper_id = old["id"] if old else uuid4()
    if old:
        await conn.execute(
            f"""
            UPDATE tenant_data.{party.papers}
            SET total_amount = $2, balance_due = $2 - amount_paid, created_at = $3::date, opening_request_id = $4,
                updated_at = now()
            WHERE id = $1
            """,
            paper_id, body.amount, day, body.request_id,
        )
    else:
        status = "issued" if party is CUSTOMER else "received"
        await conn.execute(
            f"""
            INSERT INTO tenant_data.{party.papers} (
                id, tenant_id, {party.party_id}, {party.paper_no}, status, total_amount, balance_due, created_at,
                is_opening, opening_request_id
            ) VALUES ($1, $2, $3, $4, '{status}', $5, $5, $6::date, true, $7)
            """,
            paper_id, ctx.tenant_id, party_id, f"OD-{day:%y%m%d}-{paper_id.hex[:6].upper()}", body.amount, day,
            body.request_id,
        )
    # A correction stays at the branch whose books have the due.
    branch_id = old and await conn.fetchval(
        "SELECT branch_id FROM tenant_data.ledger_entries WHERE reference_type = 'opening_due' AND reference_id = $1"
        " LIMIT 1", paper_id,
    ) or await branch.resolve(conn)
    if party is CUSTOMER:
        await conn.execute(
            "UPDATE tenant_data.invoices SET branch_id = $2, subtotal = total_amount, created_by = COALESCE(created_by, $3)"
            " WHERE id = $1", paper_id, branch_id, uid,
        )
        await store_buyer(conn, {"id": paper_id}, await customer_as_buyer(conn, party_id))
        # The status: a due that is corrected to what was paid is paid.
        await conn.execute("SELECT tenant_data.refresh_invoice_balance($1)", paper_id)

    changes = {day: body.amount}
    if old:
        changes[old_day] = changes.get(old_day, ZERO) - before
    account, sign = (RECEIVABLE, 1) if party is CUSTOMER else (PAYABLE, -1)
    for entry_date, change in sorted(changes.items()):
        await post(
            conn, ctx, ref_type="opening_due", ref_id=paper_id, entry_date=entry_date, created_by=uid,
            lines=[signed_line(account, sign * change, "Opening due", branch_id),
                   signed_line(EQUITY, -sign * change, "Opening due", branch_id)],
        )


# Statements.


_STATEMENT_SQL = {
    CUSTOMER: f"""
        WITH own AS (
            SELECT d.*, {_paper_day(CUSTOMER, "d")} AS day FROM tenant_data.invoices d
            WHERE d.customer_id = $1 AND {CUSTOMER.owed}
        ),
        lines (day, step, at, kind, reference, method, amount) AS (
            -- A return lowers its invoice's total, so what was billed is the total plus the returns.
            SELECT day, 0, created_at, CASE WHEN is_opening THEN 'opening_due' ELSE 'invoice' END, invoice_no, NULL,
                   total_amount + COALESCE((SELECT SUM(n.total_adjustment) FROM tenant_data.credit_notes n
                                            WHERE n.invoice_id = own.id), 0)
            FROM own
            UNION ALL
            SELECT n.created_at::date, 1, n.created_at, 'return', n.note_no, NULL, -n.total_adjustment
            FROM tenant_data.credit_notes n JOIN own ON own.id = n.invoice_id
            UNION ALL
            SELECT CASE WHEN s.source = 'counter' THEN s.created_at::date ELSE own.day END, 1, s.created_at,
                   'payment', own.invoice_no, s.payment_method, -s.amount
            FROM tenant_data.invoice_settlements s JOIN own ON own.id = s.invoice_id
            WHERE s.source <> 'collection' AND s.status = 'completed'
            UNION ALL
            SELECT c.collection_date, 1, c.created_at, 'payment', (
                       SELECT string_agg(i.invoice_no, ', ' ORDER BY s.created_at)
                       FROM tenant_data.invoice_settlements s JOIN tenant_data.invoices i ON i.id = s.invoice_id
                       WHERE s.collection_id = c.id AND s.status = 'completed'
                   ), c.payment_method, -c.amount
            FROM tenant_data.customer_collections c WHERE c.customer_id = $1 AND c.voided_at IS NULL
            UNION ALL
            SELECT p.created_at::date, 1, p.created_at, 'payment', own.invoice_no, p.gateway, -p.amount
            FROM tenant_data.payments p JOIN own ON own.id = p.invoice_id
            WHERE p.status = 'completed'
            UNION ALL
            SELECT r.created_at::date, 2, r.created_at, 'refund', own.invoice_no, r.payment_method, r.amount
            FROM tenant_data.invoice_refunds r JOIN own ON own.id = r.invoice_id
            UNION ALL
            SELECT r.created_at::date, 2, r.created_at, 'refund', own.invoice_no, p.gateway, r.amount
            FROM tenant_data.payment_refunds r
            JOIN tenant_data.payments p ON p.id = r.payment_id AND p.status = 'completed'
            JOIN own ON own.id = r.invoice_id
        )
    """,
    SUPPLIER: f"""
        WITH own AS (
            SELECT d.*, {_paper_day(SUPPLIER, "d")} AS day FROM tenant_data.purchase_orders d
            WHERE d.supplier_id = $1 AND {SUPPLIER.owed}
        ),
        lines (day, step, at, kind, reference, method, amount) AS (
            -- A return lowered the order by what the supplier credited. Older notes: their amount before VAT.
            SELECT day, 0, created_at, CASE WHEN is_opening THEN 'opening_due' ELSE 'purchase' END, po_no, NULL,
                   COALESCE(received_total, total_amount) + COALESCE((
                       SELECT SUM(COALESCE(n.credited, n.adjustment_amount_taxable))
                       FROM tenant_data.debit_notes n WHERE n.po_id = own.id), 0)
            FROM own
            UNION ALL
            SELECT n.created_at::date, 1, n.created_at, 'return', n.note_no, NULL,
                   -COALESCE(n.credited, n.adjustment_amount_taxable)
            FROM tenant_data.debit_notes n JOIN own ON own.id = n.po_id
            UNION ALL
            SELECT created_at::date, 1, created_at, 'payment', payment_no, payment_method, -amount
            FROM tenant_data.supplier_payments WHERE supplier_id = $1 AND voided_at IS NULL
        )
    """,
}


async def read_statement(conn, party: Party, party_id: UUID, date_from: date, date_to: date) -> dict:
    """The balance before the first day, every line with the balance after it, and the balance at the end."""
    who = await party_with_dues(conn, party, party_id)
    rows = await conn.fetch(
        f"{_STATEMENT_SQL[party]} SELECT * FROM lines WHERE amount <> 0 AND day <= $2 ORDER BY day, step, at, reference",
        party_id, date_to,
    )
    opening = balance = sum((row["amount"] for row in rows if row["day"] < date_from), ZERO)
    lines = []
    for row in rows:
        if row["day"] < date_from:
            continue
        balance += row["amount"]
        lines.append({
            "day": row["day"], "kind": row["kind"], "reference": row["reference"], "method": row["method"],
            "charge": max(row["amount"], ZERO), "credit": max(-row["amount"], ZERO), "balance": balance,
        })
    return {
        "party": dict(who), "date_from": date_from, "date_to": date_to, "opening": opening, "lines": lines,
        "charged": sum((line["charge"] for line in lines), ZERO),
        "credited": sum((line["credit"] for line in lines), ZERO), "closing": balance,
    }
