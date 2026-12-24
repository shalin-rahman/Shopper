"""Standard catalog: list it, and copy all or part of it into a shop."""

from __future__ import annotations

from decimal import Decimal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from core.dependencies import ManagerDep, SettingsDep
from core.tenant_context import TenantCtxDep
from services.catalog_data import CATEGORIES, EXPENSE_CATEGORIES
from utils.codes import barcode_for_sku, qr_payload_for_product

router = APIRouter(prefix="/v1/tenant/catalog", tags=["catalog"])


class CatalogImport(BaseModel):
    """What to copy: everything, whole categories, single items, or a mix of the last two."""

    all: bool = False
    categories: list[str] = Field(default_factory=list)
    skus: list[str] = Field(default_factory=list)
    # Selling price per SKU. An item without one is added unpriced.
    prices: dict[str, Decimal] = Field(default_factory=dict)
    vat_rate_pct: Decimal = Field(default=Decimal("0"), ge=0, le=100)
    expense_categories: bool = False


class CatalogImportResult(BaseModel):
    created: int
    skipped: int
    categories_created: int
    expense_categories_created: int


@router.get("")
async def get_catalog(ctx: TenantCtxDep, _auth: ManagerDep, settings: SettingsDep):
    """The standard catalog, with a flag on what this shop already has."""
    skus: set[str] = set()
    expenses: set[str] = set()
    # Testing mode has no database, the same as the other list endpoints.
    if ctx.dedicated_db is not None or not settings.testing:
        async with ctx.transaction() as conn:
            skus = {
                r["sku"]
                for r in await conn.fetch("SELECT sku FROM tenant_data.products WHERE sku LIKE 'STD-%'")
            }
            expenses = {
                r["name_en"] for r in await conn.fetch("SELECT name_en FROM tenant_data.expense_categories")
            }
    return {
        "categories": [
            {**c, "items": [{**i, "imported": i["sku"] in skus} for i in c["items"]]} for c in CATEGORIES
        ],
        "expense_categories": [{**e, "imported": e["name_en"] in expenses} for e in EXPENSE_CATEGORIES],
    }


def _pick(body: CatalogImport) -> list[tuple[dict, list[dict]]]:
    """The chosen items, grouped by category. Unknown slugs or SKUs are an error."""
    slugs, skus = set(body.categories), set(body.skus)
    unknown = (slugs - {c["slug"] for c in CATEGORIES}) | (
        (skus | set(body.prices)) - {i["sku"] for c in CATEGORIES for i in c["items"]}
    )
    if unknown:
        raise HTTPException(status_code=422, detail=f"Not in the standard catalog: {', '.join(sorted(unknown))}")
    if any(price <= 0 for price in body.prices.values()):
        raise HTTPException(status_code=422, detail="A price must be more than zero")

    picked = []
    for category in CATEGORIES:
        whole = body.all or category["slug"] in slugs
        items = [i for i in category["items"] if whole or i["sku"] in skus]
        if items:
            picked.append((category, items))
    return picked


@router.post("/import", response_model=CatalogImportResult)
async def import_catalog(ctx: TenantCtxDep, body: CatalogImport, settings: SettingsDep, _auth: ManagerDep):
    """Copy items into the shop. A SKU the shop already has is left as it is."""
    picked = _pick(body)
    if not picked and not body.expense_categories:
        raise HTTPException(status_code=422, detail="Choose at least one item")

    base_url = settings.storefront_public_base_url or ""
    chosen = created = categories_created = expenses_created = 0

    async with ctx.transaction() as conn:
        for order, category in enumerate(CATEGORIES):
            items = next((found for c, found in picked if c is category), None)
            if not items:
                continue
            category_id = await conn.fetchval(
                """
                INSERT INTO tenant_data.product_categories (tenant_id, name_en, name_bn, slug, sort_order)
                VALUES ($1, $2, $3, $4, $5)
                ON CONFLICT (tenant_id, slug) DO NOTHING
                RETURNING id
                """,
                ctx.tenant_id, category["name_en"], category["name_bn"], category["slug"], order,
            )
            if category_id is None:
                category_id = await conn.fetchval(
                    "SELECT id FROM tenant_data.product_categories WHERE slug = $1", category["slug"]
                )
            else:
                categories_created += 1

            skus = [i["sku"] for i in items]
            rows = await conn.fetch(
                """
                INSERT INTO tenant_data.products (
                    tenant_id, category_id, sku, name_en, name_bn, unit,
                    sell_price, vat_rate_pct, barcode, qr_payload, brand, manufacturer
                )
                SELECT $1, $2, t.sku, t.name_en, t.name_bn, t.unit, t.price, $3, t.barcode, t.qr,
                       t.brand, t.manufacturer
                FROM unnest($4::text[], $5::text[], $6::text[], $7::text[], $8::numeric[], $9::text[], $10::text[],
                            $11::text[], $12::text[])
                     AS t(sku, name_en, name_bn, unit, price, barcode, qr, brand, manufacturer)
                ON CONFLICT (tenant_id, sku) DO NOTHING
                RETURNING sku
                """,
                ctx.tenant_id,
                category_id,
                body.vat_rate_pct,
                skus,
                [i["name_en"] for i in items],
                [i["name_bn"] for i in items],
                [i["unit"] for i in items],
                [body.prices.get(sku) for sku in skus],
                [barcode_for_sku(sku) for sku in skus],
                [qr_payload_for_product(base_url, ctx.subdomain, sku) for sku in skus],
                [i["brand"] for i in items],
                [i["manufacturer"] for i in items],
            )
            chosen += len(items)
            created += len(rows)

        if body.expense_categories:
            rows = await conn.fetch(
                """
                INSERT INTO tenant_data.expense_categories (tenant_id, name_en, name_bn)
                SELECT $1, t.name_en, t.name_bn FROM unnest($2::text[], $3::text[]) AS t(name_en, name_bn)
                ON CONFLICT (tenant_id, name_en) DO NOTHING
                RETURNING id
                """,
                ctx.tenant_id,
                [e["name_en"] for e in EXPENSE_CATEGORIES],
                [e["name_bn"] for e in EXPENSE_CATEGORIES],
            )
            expenses_created = len(rows)

    return CatalogImportResult(
        created=created,
        skipped=chosen - created,
        categories_created=categories_created,
        expense_categories_created=expenses_created,
    )
