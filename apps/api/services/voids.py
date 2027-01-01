"""Voiding a saved entry, or replacing it with a corrected one. The amount of a saved row never changes."""

import json
from contextlib import asynccontextmanager
from uuid import UUID

from fastapi import HTTPException
from pydantic import BaseModel, Field, field_validator

from core.clock import shop_today
from services import ledger


class VoidRequest(BaseModel):
    reason: str = Field(min_length=3, max_length=200)
    request_id: UUID

    @field_validator("reason", mode="before")
    @classmethod
    def _trim(cls, value):
        return value.strip() if isinstance(value, str) else value


async def claim(conn, table: str, row_id: UUID, request_id: UUID):
    """Lock the row to be voided. Returns (row, True) when this request already voided it."""
    row = await conn.fetchrow(f"SELECT * FROM tenant_data.{table} WHERE id = $1 FOR UPDATE", row_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Entry not found")
    if row["voided_at"] is None:
        return row, False
    if row["void_request_id"] == request_id:
        return row, True
    raise HTTPException(status_code=409, detail="This entry was already cancelled or changed")


async def mark(conn, ctx, table: str, row_id: UUID, auth, body: VoidRequest) -> None:
    """Mark the row voided. The money comes back into the shift open now, if the caller has one."""
    # The lock a closing shift takes; the audit trigger takes it too.
    await conn.execute("SELECT pg_advisory_xact_lock(hashtextextended($1::text, 0))", str(ctx.tenant_id))
    await conn.execute(
        f"""
        UPDATE tenant_data.{table}
        SET voided_at = now(), voided_by = $2, void_reason = $3, void_request_id = $4,
            void_shift_id = (SELECT id FROM tenant_data.shifts WHERE staff_id = $2 AND closed_at IS NULL)
        WHERE id = $1
        """,
        row_id, auth["uid"], body.reason, body.request_id,
    )


async def reverse_journal(conn, ctx, ref_type: str, ref_id: UUID, staff_id, entry_date=None) -> None:
    """Post the entry's own lines with debit and credit swapped, dated today unless given. Ledger last."""
    lines = await conn.fetch(
        "SELECT account_code, debit, credit, description, branch_id FROM tenant_data.ledger_entries"
        " WHERE reference_type = $1 AND reference_id = $2",
        ref_type, ref_id,
    )
    if not lines:
        return
    await ledger.post(
        conn, ctx, ref_type=ref_type, ref_id=ref_id, entry_date=entry_date or shop_today(), created_by=staff_id,
        lines=[
            (line["account_code"], line["credit"], line["debit"], line["description"], line["branch_id"])
            for line in lines
        ],
    )


async def note_replaced(conn, ctx, table: str, old, new_id: UUID, auth, reason: str) -> None:
    """Link the two rows, and write one change-log entry that holds the old values and the new."""
    await conn.execute(f"UPDATE tenant_data.{table} SET replaces_id = $2 WHERE id = $1", new_id, old["id"])
    await note_reason(conn, ctx, table, old, new_id, auth, reason)


async def note_reason(conn, ctx, table: str, old, new_id: UUID, auth, reason: str) -> None:
    """The change-log entry of an edit."""
    new = await conn.fetchrow(f"SELECT * FROM tenant_data.{table} WHERE id = $1", new_id)
    await conn.execute(
        """
        INSERT INTO tenant_data.audit_log
            (tenant_id, table_name, record_id, action, old_values, new_values, changed_by)
        VALUES ($1, $2, $3, 'UPDATE', $4::jsonb, $5::jsonb, $6)
        """,
        ctx.tenant_id, f"tenant_data.{table}", new_id,
        json.dumps(dict(old), default=str),
        json.dumps({**dict(new), "edit_reason": reason}, default=str),
        str(auth["uid"]),
    )


async def replacement_of(conn, table: str, old_id: UUID):
    """The row that replaced this one, for a repeated edit."""
    return await conn.fetchrow(f"SELECT * FROM tenant_data.{table} WHERE replaces_id = $1", old_id)


def current_only(table: str, alias: str) -> str:
    """SQL that leaves out a row an edit has replaced, so that a page holds only what stands."""
    return (f"NOT EXISTS (SELECT 1 FROM tenant_data.{table} newer"
            f" WHERE newer.tenant_id = {alias}.tenant_id AND newer.replaces_id = {alias}.id)")


async def with_earlier(conn, rows, select: str, alias: str) -> list[dict]:
    """Each row with the rows it replaced as `earlier`, newest first. `select` reads rows of that kind by `alias`."""
    listed = [dict(row) for row in rows]
    found: dict = {}
    wanted = [row["replaces_id"] for row in listed if row["replaces_id"]]
    while wanted:
        batch = await conn.fetch(f"{select} WHERE {alias}.id = ANY($1::uuid[])", wanted)
        found.update((row["id"], dict(row)) for row in batch)
        wanted = [row["replaces_id"] for row in batch if row["replaces_id"] and row["replaces_id"] not in found]
    for row in listed:
        row["earlier"], older = [], row["replaces_id"]
        while older in found:
            row["earlier"].append(found[older])
            older = found[older]["replaces_id"]
    return listed


class Joined:
    """A tenant context inside an open transaction, so an existing save function joins it."""

    def __init__(self, ctx, conn):
        self.tenant_id = ctx.tenant_id
        self.dedicated_db = ctx.dedicated_db
        self.request = ctx.request
        self.subdomain = ctx.subdomain
        self._conn = conn

    @asynccontextmanager
    async def transaction(self):
        async with self._conn.transaction():
            yield self._conn


async def void(ctx, table: str, row_id: UUID, auth, body: VoidRequest, *, ref_type: str, lock=None, undo=None):
    """Cancel a saved entry in one transaction. A repeat of the same request changes nothing.

    `lock(conn)` takes the parent rows' locks before the shop's lock; `undo(conn, row)` reverses
    what the entry did outside the ledger.
    """
    async with ctx.transaction() as conn:
        if lock:
            await lock(conn)
        row, repeat = await claim(conn, table, row_id, body.request_id)
        if not repeat:
            await mark(conn, ctx, table, row_id, auth, body)
            if undo:
                await undo(conn, row)
            await reverse_journal(conn, ctx, ref_type, row_id, auth["uid"])
        return await conn.fetchrow(f"SELECT * FROM tenant_data.{table} WHERE id = $1", row_id)


async def edit(ctx, table: str, row_id: UUID, auth, body: VoidRequest, *, ref_type: str, save, lock=None, undo=None):
    """Void the old entry and save the corrected one, both or neither. Returns the new row.

    `save(joined, conn, old)` writes the new entry with its journal and returns its id.
    """
    async with ctx.transaction() as conn:
        if lock:
            await lock(conn)
        old, repeat = await claim(conn, table, row_id, body.request_id)
        if repeat:
            new = await replacement_of(conn, table, row_id)
            if new is None:
                raise HTTPException(status_code=409, detail="This entry was already cancelled or changed")
            return new
        await mark(conn, ctx, table, row_id, auth, body)
        if undo:
            await undo(conn, old)
        new_id = await save(Joined(ctx, conn), conn, old)
        await note_replaced(conn, ctx, table, old, new_id, auth, body.reason)
        # D54: a correction stays in the old entry's period; a void is dated today.
        await reverse_journal(conn, ctx, ref_type, row_id, auth["uid"], await old_date(conn, ref_type, row_id))
        return await conn.fetchrow(f"SELECT * FROM tenant_data.{table} WHERE id = $1", new_id)


def given(body: BaseModel, old, *names: str) -> dict:
    """Each named value: what the request sent, else what the old row has. "" clears a text."""
    return {name: old[name] if getattr(body, name) is None else getattr(body, name) for name in names}


async def old_date(conn, ref_type: str, ref_id: UUID):
    """The business date the entry was posted on, or today if it was never posted."""
    day = await conn.fetchval(
        "SELECT min(entry_date) FROM tenant_data.ledger_entries WHERE reference_type = $1 AND reference_id = $2",
        ref_type, ref_id,
    )
    return day or shop_today()


async def old_money(conn, ref_type: str, ref_id: UUID, side: str) -> tuple[UUID | None, UUID | None]:
    """Where the entry's money was: its bank account, if it was one, and the branch of that line.

    `side` is "debit" for money received and "credit" for money paid out. The rows do not keep these.
    """
    line = await conn.fetchrow(
        f"""
        SELECT b.id AS bank_account_id, l.branch_id
        FROM tenant_data.ledger_entries l
        LEFT JOIN tenant_data.bank_accounts b ON b.account_code = l.account_code
        WHERE l.reference_type = $1 AND l.reference_id = $2 AND l.{side} > 0
        ORDER BY l.created_at LIMIT 1
        """,
        ref_type, ref_id,
    )
    return (line["bank_account_id"], line["branch_id"]) if line else (None, None)
