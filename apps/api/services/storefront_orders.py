"""Orders from the shop's public page (D52). An order is a request: nothing moves until accepted."""
from __future__ import annotations

import json
from decimal import Decimal

from fastapi import HTTPException

from schemas import InvoiceLineCreate
from schemas.storefront import StorefrontOrderCreate, StorefrontOrderingOut
from services.buyer import HIGH_VALUE
from services.invoice_lines import _calculate_invoice_totals
from services.units import require_qty, round_bill, shop_rounding

# Unanswered orders a phone number, and a shop, may have at once.
MAX_OPEN_PER_PHONE = 3
MAX_OPEN_PER_SHOP = 100
DELIVERY_LINE = "Delivery / ডেলিভারি"


async def ordering_settings(conn, tenant_id) -> StorefrontOrderingOut:
    row = await conn.fetchrow(
        """
        SELECT orders_enabled, delivery_enabled, delivery_fee,
               COALESCE(delivery_vat_rate_pct, default_vat_rate_pct) AS delivery_vat_rate_pct, prices_include_vat
        FROM platform.tenant_settings WHERE tenant_id = $1
        """,
        tenant_id,
    )
    return StorefrontOrderingOut(**dict(row)) if row else StorefrontOrderingOut()


def normal_phone(raw: str) -> str:
    """One spelling for a number, so the cap cannot be passed by spacing it differently."""
    kept = "".join(c for c in raw if c not in " -()")
    digits = kept.removeprefix("+")
    if not digits.isdecimal() or not 6 <= len(digits) <= 15:
        raise HTTPException(status_code=422, detail="Enter a valid phone number")
    digits = "".join(str(int(c)) for c in digits)  # Bangla digits too
    if digits.startswith("8801"):
        return digits[2:]
    return ("+" if kept.startswith("+") else "") + digits


async def _order_lines(conn, body: StorefrontOrderCreate, ordering: StorefrontOrderingOut) -> list[dict]:
    rows = await conn.fetch(
        """
        SELECT id, name_en, name_bn, unit, sell_price, vat_rate_pct FROM tenant_data.products
        WHERE id = ANY($1::uuid[]) AND is_active AND marketplace_enabled AND sell_price IS NOT NULL
        """,
        [line.product_id for line in body.lines],
    )
    products = {r["id"]: r for r in rows}
    lines = []
    for line in body.lines:
        product = products.get(line.product_id)
        if product is None:
            raise HTTPException(status_code=409, detail="A product is no longer sold online. Reload the page")
        require_qty(product["unit"], line.qty)
        lines.append({
            "product_id": str(line.product_id),
            "description": product["name_en"] or product["name_bn"],
            "qty": str(line.qty),
            "unit_price": str(product["sell_price"]),
            "vat_rate_pct": str(product["vat_rate_pct"]),
        })
    if body.fulfilment == "delivery" and ordering.delivery_fee > 0:
        lines.append({
            "product_id": None,
            "description": DELIVERY_LINE,
            "qty": "1",
            "unit_price": str(ordering.delivery_fee),
            "vat_rate_pct": str(ordering.delivery_vat_rate_pct),
        })
    return lines


async def place_order(conn, tenant_id, body: StorefrontOrderCreate) -> tuple:
    """(order id, total). A repeat of the same request returns the first order."""
    ordering = await ordering_settings(conn, tenant_id)
    if not ordering.orders_enabled:
        raise HTTPException(status_code=403, detail="This shop does not take orders online")
    address = body.address or None
    if body.fulfilment == "delivery":
        if not ordering.delivery_enabled:
            raise HTTPException(status_code=409, detail="This shop does not deliver")
        if not address:
            raise HTTPException(status_code=422, detail="An address is needed for delivery")
    phone = normal_phone(body.phone)

    # One order at a time per shop, or two phones could pass MAX_OPEN_PER_SHOP together.
    await conn.execute("SELECT pg_advisory_xact_lock(hashtextextended($1, 0))", f"order:{tenant_id}")
    existing = await conn.fetchrow(
        "SELECT id, phone, total FROM tenant_data.storefront_orders WHERE request_id = $1", body.request_id
    )
    if existing:
        if existing["phone"] != phone:
            raise HTTPException(status_code=409, detail="This request was already used")
        return existing["id"], existing["total"]

    open_orders = await conn.fetchrow(
        """
        SELECT count(*) AS shop, count(*) FILTER (WHERE phone = $1) AS phone
        FROM tenant_data.storefront_orders WHERE status = 'new'
        """,
        phone,
    )
    if open_orders["phone"] >= MAX_OPEN_PER_PHONE or open_orders["shop"] >= MAX_OPEN_PER_SHOP:
        raise HTTPException(status_code=429, detail="Too many orders are waiting. Please call the shop")

    lines = await _order_lines(conn, body, ordering)
    decimals = await shop_rounding(conn, tenant_id)
    exact = _calculate_invoice_totals(
        [InvoiceLineCreate(**line) for line in lines], Decimal("0"), decimals.sale_line, ordering.prices_include_vat
    )[2]
    total, _ = round_bill(exact, decimals.bill_total)
    # A walk-in sale this large is refused at accept, so it is refused now.
    if total >= HIGH_VALUE:
        raise HTTPException(status_code=422, detail="This order is too large to place online. Please call the shop")

    order_id = await conn.fetchval(
        """
        INSERT INTO tenant_data.storefront_orders (
            tenant_id, request_id, customer_name, phone, fulfilment, address, note, lines,
            prices_include_vat, total
        ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8::jsonb, $9, $10)
        ON CONFLICT (tenant_id, request_id) DO NOTHING
        RETURNING id
        """,
        tenant_id,
        body.request_id,
        body.name,
        phone,
        body.fulfilment,
        address if body.fulfilment == "delivery" else None,
        body.note or None,
        json.dumps(lines),
        ordering.prices_include_vat,
        total,
    )
    if order_id is None:  # the same request id from another number, at the same moment
        raise HTTPException(status_code=409, detail="This request was already used")
    return order_id, total

