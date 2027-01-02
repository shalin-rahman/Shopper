from __future__ import annotations

import json
from decimal import Decimal
from uuid import UUID, uuid4

import asyncpg
import asyncpg.exceptions
from fastapi import APIRouter, HTTPException, Query, Response
from pydantic import BaseModel, Field

from core.dependencies import BranchDep, ManagerDep, SettingsDep, StaffDep
from core.paging import PageDep, fetch_page
from core.tenant_context import TenantCtxDep
from schemas import (
    BrandOut,
    CategoryCreate,
    CategoryOut,
    LabelRequest,
    PackCreate,
    PackOut,
    PackUpdate,
    ProductCreate,
    ProductOut,
    ProductUpdate,
    VariantRequest,
    VariantResult,
)
from services.brand_data import MANUFACTURERS, manufacturer_of
from services.ledger import EQUITY, STOCK_LOSS, post_stock
from services.price_tags import price_tags_pdf
from services.stock import record_movement
from services.units import allows_decimal, require_qty
from utils.codes import barcode_for_sku, qr_payload_for_product

router = APIRouter(prefix="/v1/tenant/products", tags=["products"])

_COLUMNS = (
    "id, tenant_id, category_id, sku, name_en, name_bn, description_en, description_bn, unit, "
    "buy_price, sell_price, mrp, vat_rate_pct, barcode, qr_payload, stock_quantity, is_active, "
    "marketplace_enabled, brand, manufacturer, size, color, variant_group, model, material, supplier_id, hs_code, "
    "shelf_location, warranty_months, has_serials, reorder_level, attributes, created_at, updated_at"
)

# Saved after the insert, the same way an edit saves them.
_DETAIL_FIELDS = (
    "manufacturer", "model", "material", "supplier_id", "hs_code", "shelf_location", "warranty_months",
    "has_serials", "reorder_level",
)


def _require_pieces(has_serials: bool, unit: str | None) -> None:
    if has_serials and allows_decimal(unit):
        raise HTTPException(status_code=400, detail="Only a product sold by the piece can have serial numbers")


def _for_role(product: ProductOut, auth: dict) -> ProductOut:
    """A cashier may not see what the shop paid (D7)."""
    if auth.get("role") == "cashier":
        product.buy_price = None
    return product


async def _check_links(conn, fields: dict, product_id: UUID | None) -> None:
    """The supplier must be this shop's, and no other product may already use the barcode."""
    if fields.get("supplier_id") is not None and not await conn.fetchval(
        "SELECT EXISTS (SELECT 1 FROM tenant_data.suppliers WHERE id = $1)", fields["supplier_id"]
    ):
        raise HTTPException(status_code=422, detail="Supplier does not exist for this tenant")
    if fields.get("barcode") is not None:
        other = await conn.fetchval(
            "SELECT sku FROM tenant_data.products WHERE barcode = $1 AND is_active "
            "AND id IS DISTINCT FROM $2::uuid LIMIT 1",
            fields["barcode"], product_id,
        )
        if other:
            raise HTTPException(status_code=409, detail=f"Barcode is already used by {other}")
        await _check_pack_barcodes(conn, fields["barcode"])


async def _check_pack_barcodes(conn, barcode: str, pack_id: UUID | None = None) -> None:
    """A barcode names one thing in the shop: a product or a pack."""
    other = await conn.fetchrow(
        "SELECT k.name_en, p.sku FROM tenant_data.product_packs k JOIN tenant_data.products p ON p.id = k.product_id "
        "WHERE k.barcode = $1 AND k.is_active AND k.id IS DISTINCT FROM $2::uuid LIMIT 1",
        barcode, pack_id,
    )
    if other:
        raise HTTPException(status_code=409, detail=f"Barcode is already used by {other['name_en']} of {other['sku']}")


async def _update_row(conn, product_id: UUID, fields: dict):
    set_parts = []
    args = []
    for key, value in fields.items():
        cast = ""
        if key == "attributes":
            value, cast = json.dumps(value), "::jsonb"
        args.append(value)
        set_parts.append(f"{key} = ${len(args)}{cast}")
    set_parts.append("updated_at = now()")
    args.append(product_id)
    return await conn.fetchrow(
        f"UPDATE tenant_data.products SET {', '.join(set_parts)} WHERE id = ${len(args)} RETURNING {_COLUMNS}",
        *args,
    )


@router.get("/categories", response_model=list[CategoryOut])
async def list_categories(ctx: TenantCtxDep, _auth: StaffDep):
    async with ctx.transaction() as conn:
        rows = await conn.fetch(
            "SELECT id, name_en, name_bn FROM tenant_data.product_categories ORDER BY sort_order, name_en"
        )
    return [CategoryOut(**dict(r)) for r in rows]


@router.post("/categories", response_model=CategoryOut, status_code=201)
async def create_category(ctx: TenantCtxDep, body: CategoryCreate, _auth: ManagerDep):
    name = body.name_en.strip()
    if not name:
        raise HTTPException(status_code=422, detail="Name must not be blank")
    slug = "-".join(name.lower().split())
    try:
        async with ctx.transaction() as conn:
            row = await conn.fetchrow(
                "INSERT INTO tenant_data.product_categories (tenant_id, name_en, name_bn, slug) "
                "VALUES ($1, $2, $3, $4) RETURNING id, name_en, name_bn",
                ctx.tenant_id, name, (body.name_bn or "").strip() or name, slug,
            )
    except asyncpg.exceptions.UniqueViolationError:
        raise HTTPException(status_code=409, detail="Category already exists")
    return CategoryOut(**dict(row))


class CategoryChange(BaseModel):
    name_en: str | None = Field(default=None, min_length=1, max_length=120)
    name_bn: str | None = Field(default=None, min_length=1, max_length=120)


@router.patch("/categories/{category_id}", response_model=CategoryOut)
async def rename_category(ctx: TenantCtxDep, category_id: UUID, body: CategoryChange, _auth: ManagerDep):
    try:
        async with ctx.transaction() as conn:
            row = await conn.fetchrow(
                "UPDATE tenant_data.product_categories SET name_en = COALESCE($2, name_en),"
                " name_bn = COALESCE($3, name_bn) WHERE id = $1 RETURNING id, name_en, name_bn",
                category_id, (body.name_en or "").strip() or None, (body.name_bn or "").strip() or None,
            )
    except asyncpg.exceptions.UniqueViolationError:
        raise HTTPException(status_code=409, detail="Category already exists")
    if not row:
        raise HTTPException(status_code=404, detail="Category not found")
    return CategoryOut(**dict(row))


@router.delete("/categories/{category_id}", status_code=204)
async def delete_category(ctx: TenantCtxDep, category_id: UUID, _auth: ManagerDep):
    in_use = HTTPException(status_code=409, detail="Products are in this category")
    try:
        async with ctx.transaction() as conn:
            if await conn.fetchval(
                "SELECT 1 FROM tenant_data.products WHERE category_id = $1 LIMIT 1", category_id,
            ):
                raise in_use
            found = await conn.fetchval(
                "DELETE FROM tenant_data.product_categories WHERE id = $1 RETURNING true", category_id,
            )
    except asyncpg.exceptions.ForeignKeyViolationError:
        raise in_use
    if not found:
        raise HTTPException(status_code=404, detail="Category not found")
    return Response(status_code=204)


@router.get("/brands", response_model=list[BrandOut])
async def list_brands(ctx: TenantCtxDep, _auth: StaffDep, settings: SettingsDep):
    """Brands to choose from: the shared list, and the ones this shop typed itself."""
    brands: dict[str, BrandOut] = {}
    if ctx.dedicated_db is not None or not settings.testing:
        async with ctx.transaction() as conn:
            rows = await conn.fetch(
                "SELECT btrim(brand) AS name, max(manufacturer) AS manufacturer FROM tenant_data.products "
                "WHERE btrim(brand) <> '' GROUP BY 1 ORDER BY 1"
            )
        brands = {r["name"].lower(): BrandOut(**dict(r)) for r in rows}
    # The shared list wins, so a known brand always has the same spelling and maker.
    brands |= {name.lower(): BrandOut(name=name, manufacturer=maker) for name, maker in MANUFACTURERS.items()}
    return sorted(brands.values(), key=lambda b: b.name.lower())


@router.get("", response_model=list[ProductOut])
async def list_products(
    ctx: TenantCtxDep, _auth: StaffDep, settings: SettingsDep, response: Response, page: PageDep,
    code: str | None = Query(None, max_length=256, description="A whole barcode, SKU or QR code, as scanned"),
    ids: list[UUID] | None = Query(None, max_length=500),
    sellable: bool = Query(False, description="Only active products with a price"),
    with_packs: bool = False,
):
    if ctx.dedicated_db is None and settings.testing:
        from utils.seed_loader import products as seed_products
        return [
            _for_role(ProductOut(**{k: Decimal(v) if k in ("buy_price", "sell_price", "mrp", "vat_rate_pct", "stock_quantity") and v else v for k, v in p.items()}), _auth)
            for p in seed_products(ctx.subdomain or "demo")
        ]

    where, args = [], []
    if code:
        args.append(code)
        where.append(
            "(p.barcode = $1 OR p.sku = $1 OR p.qr_payload = $1 OR EXISTS (SELECT 1 FROM tenant_data.product_packs k"
            " WHERE k.product_id = p.id AND k.is_active AND k.barcode = $1))"
        )
    if ids:
        args.append(ids)
        where.append(f"p.id = ANY(${len(args)}::uuid[])")
    if sellable:
        where.append("p.is_active AND p.sell_price IS NOT NULL")
    # A box's barcode finds its product; read only when there are words to look for.
    pack_codes = (
        "(SELECT string_agg(k.barcode, ' ') FROM tenant_data.product_packs k"
        " WHERE k.product_id = p.id AND k.is_active)" if page.q else "NULL"
    )
    async with ctx.transaction() as conn:
        rows = await fetch_page(
            conn, response, page,
            f"SELECT {_COLUMNS}, {pack_codes} AS pack_codes FROM tenant_data.products p"
            + (f" WHERE {' AND '.join(where)}" if where else ""),
            tuple(args),
            search=("sku", "name_en", "name_bn", "barcode", "brand", "manufacturer", "size", "color",
                    "qr_payload", "pack_codes"),
            order="sku, id",
        )
        products = [_for_role(_row_to_out(r), _auth) for r in rows]
        if with_packs:
            packs: dict[UUID, list] = {product.id: [] for product in products}
            for pack in await conn.fetch(
                f"SELECT {_PACK_COLUMNS} FROM tenant_data.product_packs"
                " WHERE is_active AND product_id = ANY($1::uuid[]) ORDER BY factor, name_en",
                list(packs),
            ):
                packs[pack["product_id"]].append(PackOut(**dict(pack)))
            for product in products:
                product.packs = packs[product.id]
    return products

@router.get("/{product_id}", response_model=ProductOut)
async def get_product(ctx: TenantCtxDep, product_id: UUID, _auth: StaffDep):
    async with ctx.transaction() as conn:
        row = await conn.fetchrow(
            f"""
            SELECT {_COLUMNS}
            FROM tenant_data.products
            WHERE id = $1
            """,
            product_id,
        )
    if not row:
        raise HTTPException(status_code=404, detail="Product not found")
    return _for_role(_row_to_out(row), _auth)

@router.post("", response_model=ProductOut, status_code=201)
async def create_product(ctx: TenantCtxDep, body: ProductCreate, settings: SettingsDep, auth: ManagerDep, branch: BranchDep):
    bc = body.barcode or barcode_for_sku(body.sku)
    qr = qr_payload_for_product(settings.storefront_public_base_url or "", ctx.subdomain, body.sku)
    _require_pieces(body.has_serials, body.unit)

    async with ctx.transaction() as conn:
        try:
            if body.category_id is not None:
                category_exists = await conn.fetchval(
                    "SELECT EXISTS (SELECT 1 FROM tenant_data.product_categories WHERE id = $1)",
                    body.category_id,
                )
                if not category_exists:
                    raise HTTPException(status_code=422, detail="Category does not exist for this tenant")
            details = {k: getattr(body, k) for k in _DETAIL_FIELDS if getattr(body, k) is not None}
            # A known brand names its maker, unless the shop gave one.
            if not body.manufacturer and (maker := manufacturer_of(body.brand)):
                details["manufacturer"] = maker
            if body.attributes:
                details["attributes"] = body.attributes
            await _check_links(conn, {**details, "barcode": body.barcode}, None)
            if not body.barcode:
                await _check_pack_barcodes(conn, bc)

            row = await conn.fetchrow(
                f"""
                INSERT INTO tenant_data.products (
                    tenant_id, category_id, sku, name_en, name_bn,
                    description_en, description_bn, unit,
                    buy_price, sell_price, mrp, vat_rate_pct,
                    barcode, qr_payload, stock_quantity, is_active, marketplace_enabled, brand, size, color
                )
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15, true, $16, $17, $18, $19)
                RETURNING {_COLUMNS}
                """,
                ctx.tenant_id,
                body.category_id,
                body.sku.strip(),
                body.name_en.strip(),
                body.name_bn.strip(),
                body.description_en,
                body.description_bn,
                body.unit.strip(),
                body.buy_price,
                body.sell_price,
                body.mrp,
                body.vat_rate_pct,
                bc,
                qr,
                Decimal("0"),
                body.marketplace_enabled,
                body.brand,
                body.size,
                body.color,
            )
            if details:
                row = await _update_row(conn, row["id"], details)

            # The product total comes from stock_levels, so the opening stock goes in as a movement.
            if body.stock_quantity > 0:
                opening = await record_movement(
                    conn, ctx, await branch.resolve(conn), row["id"], "in", body.stock_quantity,
                    "manual", None, "Initial stock", unit_cost=body.buy_price, reason_code="opening",
                )
                row = {**dict(row), "stock_quantity": await conn.fetchval(
                    "SELECT stock_quantity FROM tenant_data.products WHERE id = $1", row["id"]
                )}
                await post_stock(
                    conn, ctx, opening, EQUITY, f"Opening stock of {body.sku.strip()}", ref_type="stock_opening",
                    created_by=auth["uid"],
                )
        except asyncpg.exceptions.UniqueViolationError:
            raise HTTPException(status_code=409, detail="SKU already exists")
    return _row_to_out(row)

@router.patch("/{product_id}", response_model=ProductOut)
async def update_product(ctx: TenantCtxDep, product_id: UUID, body: ProductUpdate, auth: ManagerDep, branch: BranchDep):
    fields = body.model_dump(exclude_unset=True)
    moved = None
    if not fields:
        return await get_product(ctx, product_id, auth)

    async with ctx.transaction() as conn:
        category_id = fields.get("category_id")
        if category_id is not None:
            category_exists = await conn.fetchval(
                "SELECT EXISTS (SELECT 1 FROM tenant_data.product_categories WHERE id = $1)",
                category_id,
            )
            if not category_exists:
                raise HTTPException(status_code=422, detail="Category does not exist for this tenant")

        old = await conn.fetchrow(
            "SELECT sku, unit, stock_quantity, buy_price, has_serials FROM tenant_data.products WHERE id = $1 FOR UPDATE",
            product_id,
        )
        if not old:
            raise HTTPException(status_code=404, detail="Product not found")

        # stock_quantity is the new total. The difference moves at the chosen branch and the
        # trigger updates the product total, so the column is never set here. A total cannot be
        # split across branches, so this only works while no other branch holds stock.
        new_qty = fields.pop("stock_quantity", None)
        unit = fields.get("unit", old["unit"])
        if fields.get("has_serials", 0) is None:
            del fields["has_serials"]
        _require_pieces(fields.get("has_serials", old["has_serials"]), unit)
        stock = old["stock_quantity"] if new_qty is None else new_qty
        # Stock that already breaks the rule must not stop other edits.
        if unit != old["unit"] or stock != old["stock_quantity"]:
            require_qty(unit, stock)
        if new_qty is not None:
            diff = Decimal(str(new_qty)) - Decimal(str(old["stock_quantity"]))
            if diff != 0:
                branch_id = await branch.resolve(conn)
                elsewhere = await conn.fetchval(
                    "SELECT COALESCE(SUM(quantity), 0) FROM tenant_data.stock_levels "
                    "WHERE product_id = $1 AND branch_id <> $2",
                    product_id,
                    branch_id,
                )
                if elsewhere != 0:
                    raise HTTPException(
                        status_code=409,
                        detail="This product has stock at more than one branch. Use /inventory/adjust for each branch.",
                    )
                moved = await record_movement(
                    conn, ctx, branch_id, product_id, "in" if diff > 0 else "out", abs(diff),
                    "manual", None, "Stock adjustment",
                    unit_cost=fields.get("buy_price", old["buy_price"]), reason_code="adjustment",
                )

        # A cleared barcode goes back to the one made from the SKU.
        if "barcode" in fields and fields["barcode"] is None:
            sku = await conn.fetchval("SELECT sku FROM tenant_data.products WHERE id = $1", product_id)
            fields["barcode"] = barcode_for_sku(sku)
        await _check_links(conn, fields, product_id)

        row = await _update_row(conn, product_id, fields)
        # Last: posting locks the shop, and the product was still to be written.
        if moved:
            raised = moved["transaction_type"] == "in"
            await post_stock(
                conn, ctx, moved, EQUITY if raised else STOCK_LOSS, f"Stock total of {old['sku']} corrected",
                ref_type="stock_opening" if raised else None, created_by=auth["uid"],
            )
    return _row_to_out(row)

_PACK_COLUMNS = "id, product_id, name_en, name_bn, factor, sell_price, barcode, is_active"


async def _pack_product(conn, product_id: UUID):
    """The product, locked: two people changing its packs take turns."""
    product = await conn.fetchrow("SELECT unit FROM tenant_data.products WHERE id = $1 FOR UPDATE", product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return product


async def _check_barcode_free(conn, barcode: str, pack_id: UUID | None) -> None:
    sku = await conn.fetchval(
        "SELECT sku FROM tenant_data.products WHERE barcode = $1 AND is_active LIMIT 1", barcode
    )
    if sku:
        raise HTTPException(status_code=409, detail=f"Barcode is already used by {sku}")
    await _check_pack_barcodes(conn, barcode, pack_id)


@router.get("/{product_id}/packs", response_model=list[PackOut])
async def list_packs(ctx: TenantCtxDep, product_id: UUID, _auth: StaffDep):
    """The boxes, cartons and sacks this product is bought and sold in, also the ones switched off."""
    async with ctx.transaction() as conn:
        rows = await conn.fetch(
            f"SELECT {_PACK_COLUMNS} FROM tenant_data.product_packs WHERE product_id = $1"
            " ORDER BY is_active DESC, factor, name_en",
            product_id,
        )
    return [PackOut(**dict(r)) for r in rows]


@router.post("/{product_id}/packs", response_model=PackOut, status_code=201)
async def create_pack(ctx: TenantCtxDep, product_id: UUID, body: PackCreate, _auth: ManagerDep):
    try:
        async with ctx.transaction() as conn:
            product = await _pack_product(conn, product_id)
            require_qty(product["unit"], body.factor)
            if body.barcode:
                await _check_barcode_free(conn, body.barcode, None)
            row = await conn.fetchrow(
                f"""
                INSERT INTO tenant_data.product_packs (
                    tenant_id, product_id, name_en, name_bn, factor, sell_price, barcode
                ) VALUES ($1, $2, $3, $4, $5, $6, $7)
                RETURNING {_PACK_COLUMNS}
                """,
                ctx.tenant_id, product_id, body.name_en, body.name_bn or body.name_en, body.factor,
                body.sell_price, body.barcode,
            )
    except asyncpg.exceptions.UniqueViolationError as exc:
        raise _pack_taken(exc)
    return PackOut(**dict(row))


@router.patch("/{product_id}/packs/{pack_id}", response_model=PackOut)
async def update_pack(ctx: TenantCtxDep, product_id: UUID, pack_id: UUID, body: PackUpdate, _auth: ManagerDep):
    try:
        async with ctx.transaction() as conn:
            product = await _pack_product(conn, product_id)
            old = await conn.fetchrow(
                f"SELECT {_PACK_COLUMNS} FROM tenant_data.product_packs WHERE id = $1 AND product_id = $2",
                pack_id, product_id,
            )
            if not old:
                raise HTTPException(status_code=404, detail="Pack not found")
            new = dict(old) | body.model_dump(exclude_unset=True)
            if any(new[key] != old[key] for key in ("name_en", "name_bn", "factor")):
                if await conn.fetchval(
                    """
                    SELECT EXISTS (SELECT 1 FROM tenant_data.po_lines WHERE pack_id = $1)
                        OR EXISTS (SELECT 1 FROM tenant_data.invoice_lines WHERE pack_id = $1)
                    """,
                    pack_id,
                ):
                    raise HTTPException(
                        status_code=409,
                        detail="This pack is on a purchase or a sale, so its name and size stay. "
                               "Switch it off and make a new one.",
                    )
            if new["factor"] != old["factor"]:
                require_qty(product["unit"], new["factor"])
            if new["is_active"] and new["barcode"] and (
                not old["is_active"] or new["barcode"] != old["barcode"]
            ):
                await _check_barcode_free(conn, new["barcode"], pack_id)
            row = await conn.fetchrow(
                f"""
                UPDATE tenant_data.product_packs
                SET name_en = $2, name_bn = $3, factor = $4, sell_price = $5, barcode = $6, is_active = $7,
                    updated_at = now()
                WHERE id = $1
                RETURNING {_PACK_COLUMNS}
                """,
                pack_id, new["name_en"], new["name_bn"], new["factor"], new["sell_price"], new["barcode"],
                new["is_active"],
            )
    except asyncpg.exceptions.UniqueViolationError as exc:
        raise _pack_taken(exc)
    return PackOut(**dict(row))


def _pack_taken(exc: asyncpg.exceptions.UniqueViolationError) -> HTTPException:
    what = "Barcode is already used" if "barcode" in (exc.constraint_name or "") else "This product already has a pack with this name"
    return HTTPException(status_code=409, detail=what)


@router.post("/{product_id}/variants", response_model=VariantResult, status_code=201)
async def create_variants(
    ctx: TenantCtxDep, product_id: UUID, body: VariantRequest, settings: SettingsDep, _auth: ManagerDep
):
    """Make one product per size and colour, copied from this one and linked to it."""
    combos = [(size, color) for size in body.sizes or [None] for color in body.colors or [None]]
    if combos == [(None, None)]:
        raise HTTPException(status_code=422, detail="Give at least one size or colour")
    if len(combos) > 100:
        raise HTTPException(status_code=422, detail="Make at most 100 variants at a time")

    base_url = settings.storefront_public_base_url or ""
    created = 0
    async with ctx.transaction() as conn:
        base = await conn.fetchrow(
            f"SELECT {_COLUMNS} FROM tenant_data.products WHERE id = $1 FOR UPDATE", product_id
        )
        if not base:
            raise HTTPException(status_code=404, detail="Product not found")
        if base["size"] or base["color"]:
            raise HTTPException(status_code=409, detail="This is already a variant. Start from the original product.")

        for size, color in combos:
            parts = [part for part in (size, color) if part]
            sku = "-".join([base["sku"], *("".join(part.split()) for part in parts)])
            label = f" ({', '.join(parts)})"
            if len(sku) > 128:
                raise HTTPException(status_code=422, detail=f"SKU is too long: {sku}")
            # Random, not built from the SKU: Bangla sizes would all reduce to the same code.
            barcode = f"V{uuid4().hex[:11].upper()}"
            added = await conn.fetchval(
                """
                INSERT INTO tenant_data.products (
                    tenant_id, category_id, sku, name_en, name_bn, description_en, description_bn, unit,
                    buy_price, sell_price, mrp, vat_rate_pct, brand, manufacturer, model, material, supplier_id, hs_code,
                    shelf_location, warranty_months, has_serials, reorder_level, attributes,
                    barcode, qr_payload, size, color, variant_group
                )
                SELECT tenant_id, category_id, $2, name_en || $3, name_bn || $3, description_en,
                       description_bn, unit, buy_price, sell_price, mrp, vat_rate_pct, brand, manufacturer, model,
                       material, supplier_id, hs_code, shelf_location, warranty_months, has_serials, reorder_level,
                       attributes, $4, $5, $6, $7, id
                  FROM tenant_data.products WHERE id = $1
                ON CONFLICT (tenant_id, sku) DO NOTHING
                RETURNING id
                """,
                product_id, sku, label, barcode, qr_payload_for_product(base_url, ctx.subdomain, sku), size, color,
            )
            created += added is not None

        # The original now only stands for the style. Hide it from the till unless it still holds stock.
        await conn.execute(
            "UPDATE tenant_data.products SET variant_group = $1, is_active = (stock_quantity > 0), "
            "updated_at = now() WHERE id = $1",
            product_id,
        )
    return VariantResult(created=created, skipped=len(combos) - created)


@router.delete("/{product_id}", status_code=204)
async def delete_product(ctx: TenantCtxDep, product_id: UUID, _auth: ManagerDep):
    async with ctx.transaction() as conn:
        res = await conn.execute("UPDATE tenant_data.products SET is_active = false, updated_at = now() WHERE id = $1", product_id)
    if res == "UPDATE 0": raise HTTPException(status_code=404, detail="Product not found")
    return None

async def _tag_pdf(ctx: TenantCtxDep, wanted: list[tuple[UUID, int]], layout: str) -> Response:
    async with ctx.transaction() as conn:
        rows = await conn.fetch(
            "SELECT id, sku, name_en, sell_price, barcode, brand FROM tenant_data.products WHERE id = ANY($1::uuid[])",
            [product_id for product_id, _ in wanted],
        )
        shop = await conn.fetchval(
            "SELECT legal_title_en FROM platform.tenant_settings WHERE tenant_id = $1",
            ctx.tenant_id,
        )
    by_id = {r["id"]: r for r in rows}
    if any(product_id not in by_id for product_id, _ in wanted):
        raise HTTPException(status_code=404, detail="Product not found")
    pdf = price_tags_pdf(
        shop or ctx.subdomain or "Shopper",
        [(dict(by_id[product_id]), copies) for product_id, copies in wanted],
        layout,
    )
    return Response(content=pdf, media_type="application/pdf")


@router.post("/labels", responses={200: {"content": {"application/pdf": {}}}})
async def print_product_labels(ctx: TenantCtxDep, body: LabelRequest, _auth: StaffDep):
    """Price tags for several products at once."""
    if sum(item.copies for item in body.items) > 2400:
        raise HTTPException(status_code=422, detail="Print at most 2400 tags at a time")
    return await _tag_pdf(ctx, [(item.product_id, item.copies) for item in body.items], body.layout)


@router.get("/{product_id}/label", responses={200: {"content": {"application/pdf": {}}}})
async def get_product_label(ctx: TenantCtxDep, product_id: UUID, _auth: StaffDep):
    """Generate a printable PDF product label."""
    return await _tag_pdf(ctx, [(product_id, 1)], "roll")

def _row_to_out(row: asyncpg.Record) -> ProductOut:
    d = dict(row)
    for k in ("buy_price", "sell_price", "mrp", "vat_rate_pct", "stock_quantity", "reorder_level"):
        if d.get(k) is not None: d[k] = Decimal(str(d[k]))
    # The pool has no JSONB codec, so asyncpg returns the column as text.
    if isinstance(d.get("attributes"), str):
        d["attributes"] = json.loads(d["attributes"])
    return ProductOut(**d)
