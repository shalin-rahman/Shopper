from __future__ import annotations

import asyncio
import logging
from decimal import Decimal
import asyncpg
from fastapi import APIRouter, HTTPException, Query, Request

from core.tenant_context import TRANSACTING_TENANT_STATUSES, tenant_transaction
from routers.storefront import MAX_SEARCH_LENGTH, like_pattern
from schemas import StorefrontProductListResponse, StorefrontProductOut

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/v1/marketplace", tags=["marketplace"])

# Shops with their own database are asked one by one, only this many at once.
OWN_DATABASE_AT_ONCE = 5

def _pool(request: Request) -> asyncpg.Pool:
    pool = getattr(request.app.state, "db_pool", None)
    if pool is None:
        raise HTTPException(status_code=503, detail="Database unavailable")
    return pool

async def _search_own_database(
    request: Request, shop: asyncpg.Record, pattern: str | None, limit: int
) -> tuple[int, list[asyncpg.Record]]:
    """The same products as platform.search_public_marketplace_products, for one shop."""
    where = """
        FROM tenant_data.products
        WHERE tenant_id = $1 AND marketplace_enabled AND is_active
          AND ($2::text IS NULL OR sku ILIKE $2 OR name_en ILIKE $2 OR name_bn ILIKE $2)
    """
    async with tenant_transaction(request, shop["id"], shop["dedicated_database_name"]) as conn:
        count = await conn.fetchval(f"SELECT count(*)::int {where}", shop["id"], pattern)
        rows = await conn.fetch(
            f"""
            SELECT id, sku, name_en, name_bn, description_en, description_bn,
                   unit, sell_price, mrp, vat_rate_pct, $3::text AS tenant_subdomain
            {where}
            ORDER BY sku COLLATE "C", id LIMIT $4
            """,
            shop["id"],
            pattern,
            shop["subdomain"],
            limit,
        )
    return count, rows


@router.get("/search", response_model=StorefrontProductListResponse)
async def global_product_search(
    request: Request,
    q: str | None = Query(default=None, max_length=MAX_SEARCH_LENGTH, description="Filter by SKU or name across all stores"),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0, le=50_000),
):
    """Search only explicitly opted-in products through the restricted database function."""
    pool = _pool(request)
    pattern = like_pattern(q) if q and q.strip() else None

    async with pool.acquire() as conn:
        # These shops left their old rows in the shared database; only their own is current.
        moved = await conn.fetch(
            "SELECT id, subdomain::text AS subdomain, dedicated_database_name, status = ANY($1::text[]) AS open "
            "FROM platform.tenants WHERE dedicated_database_name IS NOT NULL ORDER BY subdomain",
            list(TRANSACTING_TENANT_STATUSES),
        )
        moved_shops = [t["subdomain"] for t in moved]
        total = await conn.fetchval(
            """
            SELECT count(*)::int
            FROM platform.search_public_marketplace_products($1)
            WHERE tenant_subdomain <> ALL($2::text[])
            """,
            pattern,
            moved_shops,
        )
        # COLLATE "C" is also Python's order, which merges the databases below.
        rows = await conn.fetch(
            """
            SELECT id, sku, name_en, name_bn, description_en, description_bn,
                   unit, sell_price, mrp, vat_rate_pct, tenant_subdomain
            FROM platform.search_public_marketplace_products($3)
            WHERE tenant_subdomain <> ALL($4::text[])
            ORDER BY sku COLLATE "C", id
            LIMIT $1 OFFSET $2
            """,
            offset + limit if moved else limit,
            0 if moved else offset,
            pattern,
            moved_shops,
        )

    if moved:
        rows = list(rows)
        gate = asyncio.Semaphore(OWN_DATABASE_AT_ONCE)

        async def ask(shop: asyncpg.Record) -> tuple[int, list[asyncpg.Record]]:
            async with gate:
                try:
                    return await _search_own_database(request, shop, pattern, offset + limit)
                except (asyncpg.PostgresError, asyncpg.InterfaceError, OSError, TimeoutError):
                    # One shop's database must not stop the search for all the others.
                    logger.exception("Marketplace search skipped shop %s", shop["subdomain"])
                    return 0, []
                except HTTPException as exc:
                    if exc.status_code != 503:  # 503: no database pool is free for this shop
                        raise
                    logger.warning("Marketplace search skipped busy shop %s", shop["subdomain"])
                    return 0, []

        open_shops = [s for s in moved if s["open"]]
        for count, found in await asyncio.gather(*(ask(shop) for shop in open_shops)):
            total += count
            rows.extend(found)
        rows.sort(key=lambda r: (r["sku"], r["id"]))
        rows = rows[offset : offset + limit]

    products = []
    for r in rows:
        d = dict(r)
        for k in ("sell_price", "mrp", "vat_rate_pct"):
            if d.get(k) is not None:
                d[k] = Decimal(str(d[k]))
        prod = StorefrontProductOut(**d)
        products.append(prod.model_dump())

    return StorefrontProductListResponse(
        tenant="global-marketplace", 
        products=products,
        total=int(total or 0)
    )
