"""The public search over shops with their own database (V50)."""
import asyncio
from contextlib import asynccontextmanager
from types import SimpleNamespace

from fastapi import HTTPException

from routers import marketplace


class _Conn:
    def __init__(self, shops):
        self.shops = shops

    async def fetch(self, sql, *_args):
        return self.shops if "FROM platform.tenants" in sql else []

    async def fetchval(self, *_args):
        return 0


def _search(monkeypatch, shops, ask):
    @asynccontextmanager
    async def acquire():
        yield _Conn(shops)

    pool = SimpleNamespace(acquire=acquire)
    request = SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace(db_pool=pool)))
    monkeypatch.setattr(marketplace, "_search_own_database", ask)
    return asyncio.run(marketplace.global_product_search(request, q=None, limit=50, offset=0))


def _shops(count):
    return [{"id": n, "subdomain": f"shop{n:02}", "dedicated_database_name": f"db{n}", "open": True}
            for n in range(count)]


def test_a_shop_with_no_free_pool_is_left_out(monkeypatch):
    async def ask(_request, shop, _pattern, _limit):
        if shop["subdomain"] == "shop00":
            raise HTTPException(status_code=503, detail="The server is busy. Please try again.")
        return 1, []

    assert _search(monkeypatch, _shops(2), ask).total == 1


def test_every_shop_is_asked_a_few_at_a_time(monkeypatch):
    asked, running, most = [], 0, 0

    async def ask(_request, shop, _pattern, _limit):
        nonlocal running, most
        running += 1
        most = max(most, running)
        await asyncio.sleep(0)
        running -= 1
        asked.append(shop["subdomain"])
        return 1, []

    assert _search(monkeypatch, _shops(25), ask).total == 25
    assert len(asked) == 25 and most == marketplace.OWN_DATABASE_AT_ONCE
