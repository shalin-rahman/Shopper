from __future__ import annotations
from contextlib import asynccontextmanager
from time import monotonic

import asyncpg
from fastapi import Request, HTTPException
from yarl import URL
from core.config import get_settings

# A pool of a shop with its own database that no request has used for this long is closed.
OWN_POOL_IDLE_SECONDS = 600


class OwnPool:
    """A shop's own pool, counting the requests that are using it."""

    def __init__(self, pool: asyncpg.Pool):
        self.pool, self.users, self.last_used = pool, 0, monotonic()

    @asynccontextmanager
    async def acquire(self):
        self.users += 1
        try:
            async with self.pool.acquire() as conn:
                yield conn
        finally:
            self.users -= 1
            self.last_used = monotonic()

    async def close(self):
        await self.pool.close()


DEDICATED_POOLS: dict[str, OwnPool] = {}

def get_main_pool(request: Request) -> asyncpg.Pool:
    pool = getattr(request.app.state, "db_pool", None)
    if pool is None:
        raise HTTPException(status_code=503, detail="Principal database unavailable")
    return pool

async def get_tenant_pool(request: Request, db_name: str | None) -> "asyncpg.Pool | OwnPool":
    """The pool to acquire from. Acquire at once: a pool nobody is using may be closed."""
    if not db_name:
        return get_main_pool(request)

    settings = get_settings()
    new_pool = None
    # Closing and creating let other requests run, so everything is looked at again after each.
    while True:
        now = monotonic()
        stale = next((
            name for name, own in DEDICATED_POOLS.items()
            if name != db_name and not own.users and now - own.last_used > OWN_POOL_IDLE_SECONDS
        ), None)
        if stale:
            await DEDICATED_POOLS.pop(stale).close()
            continue
        if db_name in DEDICATED_POOLS:
            if new_pool:  # another request was faster
                await new_pool.close()
                new_pool = None
                continue
            own = DEDICATED_POOLS[db_name]
            own.last_used = now
            return own
        if len(DEDICATED_POOLS) >= settings.db_own_pool_limit:
            idle = [name for name, own in DEDICATED_POOLS.items() if not own.users]
            if not idle:
                if new_pool:
                    await new_pool.close()
                raise HTTPException(status_code=503, detail="The server is busy. Please try again.")
            await DEDICATED_POOLS.pop(min(idle, key=lambda name: DEDICATED_POOLS[name].last_used)).close()
            continue
        if new_pool:
            DEDICATED_POOLS[db_name] = OwnPool(new_pool)
            return DEDICATED_POOLS[db_name]
        url = URL(settings.normalize_dsn(settings.database_url)).with_path(f"/{db_name}")
        # No connection is held while the shop is quiet: asyncpg drops idle ones after 5 minutes.
        new_pool = await asyncpg.create_pool(
            str(url), min_size=0,
            max_size=settings.db_pool_size, command_timeout=settings.db_query_timeout_seconds,
        )

async def close_all_pools(app_state):
    global DEDICATED_POOLS
    for dp in list(DEDICATED_POOLS.values()):
        await dp.close()
    DEDICATED_POOLS = {}
    
    if hasattr(app_state, "db_pool") and app_state.db_pool:
        await app_state.db_pool.close()
        app_state.db_pool = None
    if hasattr(app_state, "migrate_pool") and app_state.migrate_pool:
        await app_state.migrate_pool.close()
        app_state.migrate_pool = None
