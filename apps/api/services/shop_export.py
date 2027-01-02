"""Everything a shop owns, as a ZIP its admin can keep: one CSV for each table, and the receipt photos.

Passwords, tokens and gateway keys are never in it.
"""

from __future__ import annotations

import asyncio
import csv
import io
import re
import tempfile
import zipfile
from typing import IO, Any, Iterable
from uuid import UUID

import asyncpg

from services.migration_service import TENANT_EXPORT_TABLES
from services.secrets_box import SECRET_COLUMNS

_SECRET = re.compile(r"password|passwd|secret|token|private_key|app_key", re.IGNORECASE)
_NUMBER = re.compile(r"[+-]?[\d\s().-]+")
_ROWS = 500
_PHOTO_TYPES = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}


class ExportBusy(Exception):
    """This shop is already being exported."""


def is_secret(column: str) -> bool:
    return column in SECRET_COLUMNS or bool(_SECRET.search(column))


def safe_cell(value: str | None) -> str | None:
    """Text that a spreadsheet would run as a formula gets a leading apostrophe; phone numbers stay."""
    if value and value[0] in "=@\t\r\n+-" and not (value[0] in "+-" and _NUMBER.fullmatch(value)):
        return "'" + value
    return value


async def _columns(conn: asyncpg.Connection, table: str) -> list[asyncpg.Record]:
    return await conn.fetch(
        "SELECT attname AS name, format_type(atttypid, NULL) AS type FROM pg_attribute "
        "WHERE attrelid = $1::text::regclass AND attnum > 0 AND NOT attisdropped ORDER BY attnum",
        table,
    )


def _write_rows(out: IO[bytes], rows: Iterable[Any], text: list[bool]) -> None:
    buffer = io.StringIO()
    csv.writer(buffer).writerows(
        [safe_cell(v) if is_text else v for v, is_text in zip(row, text, strict=True)] for row in rows
    )
    out.write(buffer.getvalue().encode("utf-8"))


async def _write_table(conn: asyncpg.Connection, archive: zipfile.ZipFile, table: str, tenant_id: UUID) -> None:
    columns = [c for c in await _columns(conn, table) if not is_secret(c["name"]) and c["type"] != "bytea"]
    picked = []
    for c in columns:
        value = f'"{c["name"]}"'
        if table == "tenant_data.audit_log" and c["type"] == "jsonb":
            # Lines from before the audit trigger left secrets out.
            value = (f"(SELECT jsonb_object_agg(e.key, e.value) FROM jsonb_each({value}) e "
                     f"WHERE jsonb_typeof({value}) = 'object' AND e.key !~* '{_SECRET.pattern}')")
        picked.append(f"{value}::text")
    text = [c["type"] in ("text", "character varying", "jsonb") for c in columns]
    with archive.open(f"{table.split('.')[1]}.csv", "w", force_zip64=True) as out:
        # Excel reads Bangla in a CSV only after a byte order mark.
        out.write(b"\xef\xbb\xbf" + (",".join(c["name"] for c in columns) + "\r\n").encode())
        cursor = await conn.cursor(f"SELECT {', '.join(picked)} FROM {table} WHERE tenant_id = $1", tenant_id)
        while rows := await cursor.fetch(_ROWS):
            await asyncio.to_thread(_write_rows, out, rows, text)


async def _write_photos(conn: asyncpg.Connection, archive: zipfile.ZipFile, tenant_id: UUID) -> None:
    cursor = await conn.cursor(
        "SELECT expense_id, mime, data FROM tenant_data.expense_receipts WHERE tenant_id = $1", tenant_id
    )
    while rows := await cursor.fetch(10):
        for row in rows:
            name = f"expense_receipts/{row['expense_id']}.{_PHOTO_TYPES.get(row['mime'], 'bin')}"
            await asyncio.to_thread(archive.writestr, name, row["data"], zipfile.ZIP_STORED)


async def write_shop_export(conn: asyncpg.Connection, tenant_id: UUID) -> IO[bytes]:
    """The ZIP, at its start. `conn` is the shop's own transaction; the caller closes the file."""
    if not await conn.fetchval("SELECT pg_try_advisory_xact_lock(hashtextextended($1, 0))", f"shop-export:{tenant_id}"):
        raise ExportBusy
    file = tempfile.SpooledTemporaryFile(max_size=8 * 1024 * 1024)
    try:
        with zipfile.ZipFile(file, "w", zipfile.ZIP_DEFLATED) as archive:
            await _write_table(conn, archive, "platform.tenant_settings", tenant_id)
            for table in TENANT_EXPORT_TABLES:
                await _write_table(conn, archive, f"tenant_data.{table}", tenant_id)
            await _write_photos(conn, archive, tenant_id)
        file.seek(0)
        return file
    except BaseException:
        file.close()
        raise
