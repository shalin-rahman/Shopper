"""Pools of shops with their own database: closed when idle, and their number is limited."""

from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from core import db


class FakePool:
    def __init__(self, dsn, **kwargs):
        self.name, self.kwargs, self.closed = dsn.rsplit("/", 1)[1], kwargs, False

    def acquire(self):
        return self

    async def __aenter__(self):
        return object()

    async def __aexit__(self, *_):
        return False

    async def close(self):
        self.closed = True


@pytest.fixture
def clock(monkeypatch):
    now = [1000.0]

    async def create_pool(dsn, **kwargs):
        return FakePool(dsn, **kwargs)

    monkeypatch.setattr(db.asyncpg, "create_pool", create_pool)
    monkeypatch.setattr(db, "DEDICATED_POOLS", {})
    monkeypatch.setattr(db, "monotonic", lambda: now[0])
    monkeypatch.setattr(
        db, "get_settings",
        lambda: SimpleNamespace(
            normalize_dsn=lambda dsn: dsn, database_url="postgresql://u:p@h/main",
            db_pool_size=7, db_query_timeout_seconds=12, db_own_pool_limit=2,
        ),
    )
    return now


async def _pool(name, clock):
    clock[0] += 1
    return await db.get_tenant_pool(None, name)


async def test_an_own_pool_keeps_no_connection_when_quiet(clock):
    assert (await _pool("a", clock)).pool.kwargs["min_size"] == 0


async def test_over_the_limit_the_pool_used_longest_ago_is_closed(clock):
    a, b = await _pool("a", clock), await _pool("b", clock)
    await _pool("a", clock)
    await _pool("c", clock)
    assert sorted(db.DEDICATED_POOLS) == ["a", "c"]
    assert b.pool.closed and not a.pool.closed


async def test_a_pool_in_use_is_never_closed(clock):
    a, b = await _pool("a", clock), await _pool("b", clock)
    async with a.acquire():
        clock[0] += db.OWN_POOL_IDLE_SECONDS + 1
        await _pool("c", clock)
        assert not a.pool.closed and b.pool.closed
        async with db.DEDICATED_POOLS["c"].acquire():
            with pytest.raises(HTTPException) as refused:
                await _pool("d", clock)
    assert refused.value.status_code == 503
    assert sorted(db.DEDICATED_POOLS) == ["a", "c"]


async def test_an_idle_pool_is_closed(clock):
    a = await _pool("a", clock)
    clock[0] += db.OWN_POOL_IDLE_SECONDS + 1
    await _pool("b", clock)
    assert list(db.DEDICATED_POOLS) == ["b"]
    assert a.pool.closed
