"""How often a password may be tried (V9).

5 wrong passwords for one account from one address in 15 minutes: that address waits 15
minutes for that account. 50 from all addresses in an hour: everybody waits 15 minutes for it.
Each step is its own short transaction on the main database, so a refused sign-in still counts.
"""

from __future__ import annotations

import hashlib
import ipaddress
import math
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from uuid import UUID

import asyncpg
from fastapi import HTTPException, Request

WAIT = timedelta(minutes=15)
ADDRESS_TRIES, ADDRESS_WINDOW = 5, timedelta(minutes=15)
ACCOUNT_TRIES, ACCOUNT_WINDOW = 50, timedelta(hours=1)
_KEEP = timedelta(hours=2)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _account(username: str) -> str:
    return hashlib.sha256(username.strip().lower().encode("utf-8", "replace")).hexdigest()


def client_address(request: Request) -> str:
    """The visitor's address from the gateway. An IPv6 visitor owns a whole /64, so that counts as one."""
    peer = request.client.host if request.client else "unknown"
    for text in (request.headers.get("x-real-ip", ""), peer):
        try:
            address = ipaddress.ip_address(text.strip())
        except ValueError:
            continue
        if address.version == 6:
            if address.ipv4_mapped:
                return str(address.ipv4_mapped)
            return str(ipaddress.ip_network((int(address), 64), strict=False))
        return str(address)
    return peer[:64]


@dataclass(frozen=True)
class Attempt:
    pool: asyncpg.Pool | None
    tenant_id: UUID | None = None
    account: str = ""
    address: str = ""
    row_id: int = 0

    async def succeeded(self) -> None:
        """The password was right: forget this try and the address's wrong ones."""
        if self.pool is None:
            return
        async with self.pool.acquire() as conn:
            await conn.execute(
                "DELETE FROM platform.login_attempts WHERE id = $1 OR (account = $2"
                " AND tenant_id IS NOT DISTINCT FROM $3 AND address = $4 AND NOT locks_account)",
                self.row_id, self.account, self.tenant_id, self.address,
            )


async def start(request: Request, tenant_id: UUID | None, username: str) -> Attempt:
    """Count a try before its password is checked, or answer 429 while the caller must wait.

    Counted first, so tries sent at the same moment cannot all pass. `tenant_id` None is the
    platform admin's account.
    """
    pool = getattr(request.app.state, "db_pool", None)
    if pool is None:
        return Attempt(None)
    account, address = _account(username), client_address(request)
    async with pool.acquire() as conn, conn.transaction():
        await conn.execute(
            "SELECT pg_advisory_xact_lock(hashtextextended($1, 0))", f"login:{tenant_id}:{account}"
        )
        now = _now()
        rows = await conn.fetch(
            "SELECT address, at, locks_address, locks_account FROM platform.login_attempts"
            " WHERE account = $1 AND tenant_id IS NOT DISTINCT FROM $2 AND at > $3 ORDER BY id",
            account, tenant_id, now - ACCOUNT_WINDOW,
        )
        by_address = by_account = 1  # with this one
        locked_at = None
        for row in rows:
            here = row["address"] == address
            by_account = 1 if row["locks_account"] else by_account + 1
            if here:
                if row["locks_address"]:
                    by_address = 1
                elif row["at"] > now - ADDRESS_WINDOW:
                    by_address += 1
            if row["locks_account"] or (here and row["locks_address"]):
                locked_at = row["at"]
        if locked_at is not None and locked_at + WAIT > now:
            seconds = math.ceil((locked_at + WAIT - now).total_seconds())
            raise HTTPException(
                status_code=429,
                detail="Too many wrong passwords. Wait before trying again.",
                headers={"Retry-After": str(seconds)},
            )
        row_id = await conn.fetchval(
            "INSERT INTO platform.login_attempts"
            " (tenant_id, account, address, at, locks_address, locks_account)"
            " VALUES ($1, $2, $3, $4, $5, $6) RETURNING id",
            tenant_id, account, address, now,
            by_address >= ADDRESS_TRIES, by_account >= ACCOUNT_TRIES,
        )
        # SKIP LOCKED: two sign-ins cleaning up at once must not wait for each other.
        await conn.execute(
            "DELETE FROM platform.login_attempts WHERE id IN (SELECT id FROM platform.login_attempts"
            " WHERE at < $1 LIMIT 500 FOR UPDATE SKIP LOCKED)",
            now - _KEEP,
        )
    return Attempt(pool, tenant_id, account, address, row_id)


async def clear_account(request: Request, tenant_id: UUID, username: str) -> None:
    """An admin set a new password: the account's owner may sign in at once."""
    pool = getattr(request.app.state, "db_pool", None)
    if pool is None:
        return
    async with pool.acquire() as conn:
        await conn.execute(
            "DELETE FROM platform.login_attempts WHERE account = $1 AND tenant_id = $2",
            _account(username), tenant_id,
        )


# No user name holds a NUL, so wrong admin keys are counted apart from every account.
_ADMIN_KEY = "\0admin-key"


async def refuse_locked_key(request: Request) -> None:
    """429 while this address must wait after wrong admin keys, whatever key it sends now."""
    pool = getattr(request.app.state, "db_pool", None)
    if pool is None:
        return
    now = _now()
    async with pool.acquire() as conn:
        locked_at = await conn.fetchval(
            "SELECT max(at) FROM platform.login_attempts WHERE account = $1 AND tenant_id IS NULL"
            " AND address = $2 AND locks_address AND at > $3",
            _account(_ADMIN_KEY), client_address(request), now - WAIT,
        )
    if locked_at is not None:
        raise HTTPException(
            status_code=429,
            detail="Too many wrong admin keys. Wait before trying again.",
            headers={"Retry-After": str(math.ceil((locked_at + WAIT - now).total_seconds()))},
        )


async def count_wrong_key(request: Request) -> None:
    """A wrong admin key counts like a wrong password."""
    await start(request, None, _ADMIN_KEY)
