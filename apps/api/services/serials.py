"""IMEI and serial numbers (D55).

A product marked `has_serials` may have numbered pieces. Stock is counted as before; a number only says which
piece it is, so a shop can mark a product it already has in stock and give the numbers later. What must hold:
the numbers in stock at a branch are never more than the pieces there (`check_left`, called by
`services.stock`). The caller holds the lock on the product rows, and no function here reads stock levels first.
"""

from __future__ import annotations

from collections.abc import Iterable
from contextlib import asynccontextmanager
from decimal import Decimal
from uuid import UUID

import asyncpg
from fastapi import HTTPException

MAX_LENGTH = 60


def clean(numbers: Iterable[str] | None) -> list[str]:
    """Upper case without spaces, in the order given. The same number twice is a mistake."""
    found = ["".join(str(n).split()).upper() for n in numbers or []]
    found = [n for n in found if n]
    for number in found:
        if len(number) > MAX_LENGTH:
            raise HTTPException(status_code=400, detail=f"A serial number has at most {MAX_LENGTH} characters")
        if found.count(number) > 1:
            raise HTTPException(status_code=400, detail=f"Serial number {number} is given twice")
    return found


def clean_till(numbers: Iterable[str] | None, qty: Decimal) -> list[str]:
    """As `clean`, for a sale that has already happened: what cannot be a number is left out, not refused."""
    found = ("".join(str(n).split()).upper() for n in numbers or [])
    return list(dict.fromkeys(n for n in found if 0 < len(n) <= MAX_LENGTH))[:int(qty)]


def require_marked(has_serials: bool, numbers: list[str]) -> None:
    if numbers and not has_serials:
        raise HTTPException(status_code=400, detail="This product is not marked as having serial numbers")


def require_at_most(qty: Decimal, numbers: list[str]) -> None:
    if len(numbers) > qty:
        raise HTTPException(status_code=400, detail="There are more serial numbers than pieces")


def require_all(has_serials: bool, qty: Decimal, numbers: list[str]) -> None:
    """A sale in the shop names every piece of a marked product."""
    require_marked(has_serials, numbers)
    if has_serials and len(numbers) != qty:
        raise HTTPException(status_code=400, detail="Give one serial number for each piece")


@asynccontextmanager
async def _in_stock_once():
    try:
        yield
    except asyncpg.UniqueViolationError:
        raise HTTPException(status_code=409, detail="This serial number is already in stock")


async def log(
    conn, ctx, ids: Iterable[UUID], kind: str, *, branch_id: UUID | None = None, tx_id: UUID | None = None,
    line_id: UUID | None = None, note: str | None = None,
) -> None:
    ids = list(ids)
    if ids:
        await conn.execute(
            """
            INSERT INTO tenant_data.serial_events
                (tenant_id, serial_id, kind, branch_id, stock_transaction_id, invoice_line_id, note)
            SELECT $1, id, $3, COALESCE($4, branch_id), $5, $6, $7
              FROM tenant_data.serial_numbers WHERE id = ANY($2::uuid[])
            """,
            ctx.tenant_id, ids, kind, branch_id, tx_id, line_id, note,
        )


NUMBERS_NEEDED = "Give the serial numbers of the pieces that leave stock"


async def check_left(conn, branch_id: UUID, product_id: UUID) -> None:
    """After a movement that took pieces without a number: were there that many?"""
    short = await conn.fetchval(
        """
        SELECT count(n.id) > COALESCE((SELECT quantity FROM tenant_data.stock_levels
                                        WHERE branch_id = $1 AND product_id = $2), 0)
          FROM tenant_data.serial_numbers n
          JOIN tenant_data.products p ON p.id = n.product_id AND p.has_serials
         WHERE n.product_id = $2 AND n.branch_id = $1 AND n.status = 'in_stock'
        """,
        branch_id, product_id,
    )
    if short:
        raise HTTPException(status_code=409, detail=NUMBERS_NEEDED)


async def add(conn, ctx, branch_id: UUID, product_id: UUID, numbers: list[str], *, kind: str, tx_id: UUID | None = None) -> None:
    """Put numbers in stock. One sold or taken out before may come back, for example bought from a customer."""
    if not numbers:
        return
    async with _in_stock_once():
        ids = await conn.fetch(
            """
            INSERT INTO tenant_data.serial_numbers (tenant_id, product_id, serial_no, status, branch_id)
            SELECT $1, $2, n, 'in_stock', $3 FROM unnest($4::text[]) n ORDER BY n
            ON CONFLICT (tenant_id, product_id, serial_no) DO UPDATE
               SET status = 'in_stock', branch_id = EXCLUDED.branch_id, invoice_line_id = NULL, updated_at = now()
             WHERE tenant_data.serial_numbers.status <> 'in_stock'
            RETURNING id
            """,
            ctx.tenant_id, product_id, branch_id, numbers,
        )
    if len(ids) != len(numbers):
        raise HTTPException(status_code=409, detail="A serial number is already in stock")
    await log(conn, ctx, [r["id"] for r in ids], kind, tx_id=tx_id)


async def take(conn, branch_id: UUID, product_id: UUID, numbers: list[str], *, move_to: UUID | None = None) -> list[UUID]:
    """Take numbers out of a branch, or move them to another one. The caller logs them with its movement."""
    if not numbers:
        return []
    rows = await conn.fetch(
        """
        UPDATE tenant_data.serial_numbers
           SET status = CASE WHEN $4::uuid IS NULL THEN 'gone' ELSE status END,
               branch_id = COALESCE($4, branch_id), updated_at = now()
         WHERE product_id = $1 AND branch_id = $2 AND serial_no = ANY($3::text[]) AND status = 'in_stock'
        RETURNING id, serial_no
        """,
        product_id, branch_id, numbers, move_to,
    )
    missing = sorted(set(numbers) - {r["serial_no"] for r in rows})
    if missing:
        raise HTTPException(status_code=409, detail=f"Serial number {missing[0]} is not in stock at this branch")
    return [r["id"] for r in rows]


async def sell(
    conn, ctx, branch_id: UUID, product_id: UUID, line_id: UUID, qty: Decimal, numbers: list[str],
    *, accept_all: bool = False, fill: bool = False,
) -> int:
    """Give the numbers to a sale line, before its stock movement. Returns how many of them were in stock:
    a number the shop never entered is taken as one of the pieces without a number.

    `accept_all` is for a sale that has already happened (a till) or has no numbers yet (the web shop): a
    number that cannot be sold is left out and the line is listed as "number missing".
    `fill` adds numbers to a line that was sold without them.
    """
    rows = {
        r["serial_no"]: r for r in await conn.fetch(
            "SELECT id, serial_no, status, branch_id FROM tenant_data.serial_numbers"
            " WHERE product_id = $1 AND serial_no = ANY($2::text[]) FOR UPDATE",
            product_id, numbers,
        )
    }
    elsewhere = {
        r["serial_no"] for r in await conn.fetch(
            "SELECT serial_no FROM tenant_data.serial_numbers"
            " WHERE product_id <> $1 AND serial_no = ANY($2::text[]) AND status = 'in_stock'",
            product_id, numbers,
        )
    }
    sold, known = [], 0
    for number in numbers:
        row = rows.get(number)
        problem = None
        if row and row["status"] == "sold":
            problem = f"Serial number {number} is already sold"
        elif row and row["status"] == "in_stock" and row["branch_id"] != branch_id:
            problem = f"Serial number {number} is in stock at another branch"
        elif number in elsewhere:
            problem = f"Serial number {number} belongs to another product"
        if problem:
            if not accept_all:
                raise HTTPException(status_code=409, detail=problem)
            if row:
                await log(conn, ctx, [row["id"]], "refused", branch_id=branch_id, line_id=line_id)
            continue
        if row and row["status"] == "in_stock":
            known += 1
        sold.append(number)
    if sold:
        ids = await conn.fetch(
            """
            INSERT INTO tenant_data.serial_numbers
                (tenant_id, product_id, serial_no, status, branch_id, invoice_line_id)
            SELECT $1, $2, n, 'sold', $3, $4 FROM unnest($5::text[]) n ORDER BY n
            ON CONFLICT (tenant_id, product_id, serial_no) DO UPDATE
               SET status = 'sold', branch_id = EXCLUDED.branch_id, invoice_line_id = EXCLUDED.invoice_line_id,
                   updated_at = now()
            RETURNING id
            """,
            ctx.tenant_id, product_id, branch_id, line_id, sold,
        )
        await log(conn, ctx, [r["id"] for r in ids], "sold", line_id=line_id)
    if fill:
        await conn.execute(
            "UPDATE tenant_data.invoice_lines SET serials = COALESCE(serials, '{}') || $2::text[],"
            " serials_missing = serials_missing - $3 WHERE id = $1",
            line_id, sold, len(sold),
        )
    else:
        await conn.execute(
            "UPDATE tenant_data.invoice_lines SET serials = $2, serials_missing = $3 WHERE id = $1",
            line_id, sold or None, max(0, int(qty) - len(sold)),
        )
    return known


async def _back(conn, ctx, rows, kind: str, tx_id: UUID | None = None) -> None:
    """Numbers back in stock at the branch they left. `rows` have id and invoice_line_id."""
    if not rows:
        return
    async with _in_stock_once():
        await conn.execute(
            "UPDATE tenant_data.serial_numbers SET status = 'in_stock', invoice_line_id = NULL, updated_at = now()"
            " WHERE id = ANY($1::uuid[])",
            [r["id"] for r in rows],
        )
    for row in rows:
        await log(conn, ctx, [row["id"]], kind, tx_id=tx_id, line_id=row["invoice_line_id"])


async def release_invoice(conn, ctx, invoice_id: UUID) -> None:
    """A cancelled or corrected bill gives its numbers back."""
    rows = await conn.fetch(
        "SELECT n.id, n.invoice_line_id FROM tenant_data.serial_numbers n"
        " JOIN tenant_data.invoice_lines l ON l.id = n.invoice_line_id WHERE l.invoice_id = $1 ORDER BY n.id",
        invoice_id,
    )
    await _back(conn, ctx, rows, "sale_cancelled")
    await conn.execute(
        "UPDATE tenant_data.invoice_lines SET serials_missing = 0 WHERE invoice_id = $1 AND serials_missing > 0",
        invoice_id,
    )


async def give_back(conn, ctx, returned: dict[UUID, Decimal], left: dict[UUID, Decimal], numbers: list[str]) -> None:
    """Free the numbers of returned goods: `returned` and `left` are pieces for each sale line.

    A line that is returned whole needs no numbers. For a part, the numbers still sold may not be more than
    the pieces the customer keeps.
    """
    rows = await conn.fetch(
        "SELECT id, serial_no, invoice_line_id FROM tenant_data.serial_numbers"
        " WHERE invoice_line_id = ANY($1::uuid[]) ORDER BY id",
        list(returned),
    )
    unknown = sorted(set(numbers) - {r["serial_no"] for r in rows})
    if unknown:
        raise HTTPException(status_code=400, detail=f"Serial number {unknown[0]} was not sold on this line")
    free = []
    for line_id, qty in returned.items():
        held = [r for r in rows if r["invoice_line_id"] == line_id]
        chosen = [r for r in held if r["serial_no"] in numbers]
        if left[line_id] <= 0:
            chosen = held
        elif len(chosen) > qty:
            raise HTTPException(status_code=400, detail="There are more serial numbers than pieces")
        elif len(held) - len(chosen) > left[line_id]:
            raise HTTPException(status_code=400, detail="Choose the serial numbers that come back")
        free += chosen
        await conn.execute(
            "UPDATE tenant_data.invoice_lines SET serials_missing = LEAST(serials_missing, $2) WHERE id = $1"
            " AND serials_missing > 0",
            line_id, max(0, int(left[line_id]) - (len(held) - len(chosen))),
        )
    await _back(conn, ctx, free, "returned")


async def of_movement(conn, tx_id: UUID):
    """The numbers a stock-in brought or a write-off took."""
    return await conn.fetch(
        "SELECT DISTINCT n.id, n.serial_no, n.status, n.invoice_line_id, n.branch_id, e.kind, e.branch_id AS at_branch"
        " FROM tenant_data.serial_events e"
        " JOIN tenant_data.serial_numbers n ON n.id = e.serial_id"
        " WHERE e.stock_transaction_id = $1 AND e.kind IN ('received', 'written_off') ORDER BY n.id",
        tx_id,
    )


async def undone(conn, tx_id: UUID) -> list[str]:
    """The numbers `undo_movement` took back, for the movement that corrects this one."""
    rows = await conn.fetch(
        "SELECT DISTINCT n.serial_no FROM tenant_data.serial_events e"
        " JOIN tenant_data.serial_numbers n ON n.id = e.serial_id"
        " WHERE e.stock_transaction_id = $1 AND e.kind = 'undone' ORDER BY n.serial_no",
        tx_id,
    )
    return [r["serial_no"] for r in rows]


async def undo_movement(conn, ctx, tx_id: UUID) -> None:
    """A stock change that is taken back takes its numbers back. The caller checks what is left."""
    rows = await of_movement(conn, tx_id)
    came = []
    for row in rows:
        if row["kind"] == "received" and row["status"] == "in_stock":
            if row["branch_id"] != row["at_branch"]:
                raise HTTPException(
                    status_code=409,
                    detail=f"Serial number {row['serial_no']} has moved to another branch. Move it back first",
                )
            came.append(row["id"])
    if came:
        await conn.execute(
            "UPDATE tenant_data.serial_numbers SET status = 'gone', updated_at = now() WHERE id = ANY($1::uuid[])", came
        )
        await log(conn, ctx, came, "undone", tx_id=tx_id)
    await _back(
        conn, ctx, [r for r in rows if r["kind"] == "written_off" and r["status"] == "gone"], "undone", tx_id
    )
