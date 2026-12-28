"""Errors of the API, the web app and the till (D23): cleaned, then counted in platform.error_reports.

Nothing from a request is kept. Messages lose quoted text, numbers, addresses, tokens, query
strings and non-English words; a stack keeps only its frame lines.
"""

from __future__ import annotations

import asyncio
import logging
import re
import traceback

from fastapi import Request

_log = logging.getLogger(__name__)

_STORE_SECONDS = 5
_STACK_BYTES = 8192

_ORIGIN = re.compile(r"https?://[^/\s'\")]+")
_QUERY = re.compile(r"\?[^\s'\"():]+")
_TOKEN = re.compile(r"Bearer\s+\S+|eyJ[\w-]+\.[\w-]+\.[\w-]+")
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_QUOTED = re.compile(r"\"[^\"]*\"|(?<![A-Za-z])'[^']*'|=\([^)]*\)")
_NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
_FOREIGN = re.compile(r"[^\x00-\x7f]+")
_FRAME = re.compile(r"^\s*(at |#\d+\s)|@.*:\d+:\d+\s*$")
_ID_SEGMENT = re.compile(r"(?<=/)(?:[0-9a-fA-F]{8}-[0-9a-fA-F-]{27}|\d[\d-]*)(?=/|$)")


def _strip_secrets(text: str) -> str:
    text = _QUERY.sub("", _ORIGIN.sub("", text))
    return _EMAIL.sub("…", _TOKEN.sub("…", text))


def clean_message(text: str) -> str:
    text = _strip_secrets(text.split("DETAIL:")[0])
    text = _QUOTED.sub("…", text)
    text = _FOREIGN.sub("…", _NUMBER.sub("#", text))
    return text.strip()[:500]


def clean_stack(text: str) -> str:
    frames = [_strip_secrets(line) for line in text.splitlines() if _FRAME.search(line)]
    return "\n".join(frames).encode()[:_STACK_BYTES].decode(errors="ignore")


def clean_place(text: str) -> str:
    path = _strip_secrets(text.split("?")[0].split("#")[0])
    return _ID_SEGMENT.sub(":id", path)[:200]


def clean_name(text: str, size: int = 100) -> str:
    return re.sub(r"[^\w.$<>+-]", "", text)[:size]


async def _save(pool, subdomain: str, values: tuple) -> None:
    async with pool.acquire() as conn:
        await conn.execute(
            """
            INSERT INTO platform.error_reports AS e
                (source, app_version, place, error_type, message, stack, trace_id, tenant_id)
            VALUES ($1, $2, $3, $4, $5, $6, $7,
                    (SELECT id FROM platform.tenants WHERE subdomain = $8))
            ON CONFLICT (source, place, error_type) DO UPDATE SET
                app_version = excluded.app_version, message = excluded.message,
                stack = excluded.stack, trace_id = excluded.trace_id,
                tenant_id = excluded.tenant_id, last_seen = now(), count = e.count + 1,
                done_at = NULL
            """,
            *values,
            subdomain,
        )
        await conn.execute("DELETE FROM platform.error_reports WHERE last_seen < now() - interval '90 days'")


async def record(request: Request, *, source: str, app_version: str, place: str,
                 error_type: str, message: str, stack: str) -> None:
    """Store one error on its own connection. A failure is logged and nothing else."""
    pool = getattr(request.app.state, "db_pool", None)
    if pool is None:
        return
    values = (source, app_version, place, error_type, message, stack,
              getattr(request.state, "trace_id", None))
    try:
        subdomain = getattr(request.state, "tenant_subdomain", "")
        await asyncio.wait_for(_save(pool, subdomain, values), _STORE_SECONDS)
    except Exception:
        _log.exception("Could not store an error report")


async def record_failure(request: Request, exc: Exception) -> None:
    """An error of the API itself, stored after the request's transaction has ended."""
    route = getattr(request.scope.get("route"), "path", None) or clean_place(request.url.path)
    frames = traceback.extract_tb(exc.__traceback__)
    stack = "\n".join(
        f"{'/'.join(f.filename.replace(chr(92), '/').split('/')[-3:])}:{f.lineno} {f.name}"
        for f in reversed(frames)
    )
    await record(
        request,
        source="api",
        app_version=request.app.version,
        place=f"{request.method} {route}",
        error_type=type(exc).__name__,
        message=clean_message(str(exc)),
        stack=stack.encode()[:_STACK_BYTES].decode(errors="ignore"),
    )
