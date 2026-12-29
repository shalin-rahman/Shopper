"""Long lists in pages: `limit`, `offset`, `q`, and the number of all matching rows in X-Total-Count."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Query, Response


@dataclass(frozen=True)
class Page:
    limit: int
    offset: int
    q: str | None


def _page(
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    q: str | None = Query(None, max_length=128, description="Part of a name or number"),
) -> Page:
    return Page(limit, offset, (q or "").strip() or None)


PageDep = Annotated[Page, Depends(_page)]


async def fetch_page(
    conn, response: Response, page: Page, sql: str, args: tuple = (), *, search: tuple[str, ...], order: str,
) -> list:
    """One page of `sql`. The names in `search` and `order` are its columns, and are ours, never the caller's."""
    args = list(args)
    matched = f"FROM ({sql}) listed"
    if page.q:
        args.append(page.q)
        matched += f" WHERE strpos(lower(concat_ws(E'\\n', {', '.join(search)})), lower(${len(args)})) > 0"
    n = len(args)
    rows = await conn.fetch(
        f"SELECT *, count(*) OVER () AS full_count {matched} ORDER BY {order} LIMIT ${n + 1} OFFSET ${n + 2}",
        *args, page.limit, page.offset,
    )
    if rows:
        total = rows[0]["full_count"]
    else:
        total = await conn.fetchval(f"SELECT count(*) {matched}", *args) if page.offset else 0
    response.headers["X-Total-Count"] = str(total)
    return rows
