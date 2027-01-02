"""Packs: a named number of base units of one product, such as a box of 24 (D10).

Stock is always in the base unit. A line bought or sold by pack also keeps the pack, how many, and the
factor of that day, and its money comes from the pack's price, never from the rounded price of one piece.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal
from uuid import UUID

from fastapi import HTTPException

from services.units import format_qty

# A line on paper. Its pack still has the name it was sold under: a used pack cannot be renamed.
PAPER_LINES = """
    SELECT l.*,
           (SELECT i.prices_include_vat FROM tenant_data.invoices i WHERE i.id = l.invoice_id) AS price_has_vat,
           p.name_en, p.name_bn, p.sku, p.unit, k.name_en AS pack_name_en, k.name_bn AS pack_name_bn
    FROM tenant_data.invoice_lines l
    LEFT JOIN tenant_data.products p ON p.id = l.product_id
    LEFT JOIN tenant_data.product_packs k ON k.id = l.pack_id
    WHERE l.invoice_id = $1
"""


def check_line(line, base: tuple[str, ...], pack: tuple[str, ...]) -> None:
    """Raise ValueError unless the line is given in base units or in packs, and not in both."""
    by_pack = line.pack_id is not None
    needed, unwanted = (pack, base) if by_pack else (base, pack)
    missing = [name for name in needed if getattr(line, name) is None]
    if missing:
        raise ValueError(f"Give {' and '.join(missing)}")
    if any(getattr(line, name) is not None for name in unwanted):
        raise ValueError(f"A line {'with' if by_pack else 'without'} a pack takes no {' or '.join(unwanted)}")
    if by_pack:
        check_count(line.pack_qty)


def check_count(pack_qty: Decimal) -> None:
    if pack_qty != round(pack_qty, 0):
        raise ValueError(f"The number of packs must be whole, not {format_qty(pack_qty)}")


async def find_pack(conn, product_id: UUID, pack_id: UUID):
    pack = await conn.fetchrow(
        "SELECT id, factor, is_active, name_en, name_bn FROM tenant_data.product_packs WHERE id = $1 AND product_id = $2",
        pack_id, product_id,
    )
    if not pack:
        raise HTTPException(status_code=422, detail="This product has no such pack")
    return pack


def require_active(pack) -> None:
    if not pack["is_active"]:
        raise HTTPException(status_code=422, detail="This pack is switched off")


def piece_price(pack_price: Decimal, factor: Decimal) -> Decimal:
    """What one base unit costs in a pack, as the NUMERIC(18, 4) columns keep it."""
    return (pack_price / factor).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)


def paper_qty(line, is_bn: bool = False) -> str:
    """As printed: "1.5", or "2 box (24 pcs)" for a line sold by pack."""
    if not line.get("pack_id"):
        return format_qty(line["qty"])
    name = line["pack_name_bn"] if is_bn else line["pack_name_en"]
    return f"{format_qty(line['pack_qty'])} {name} ({format_qty(line['qty'])} {line['unit']})"


def paper_price(line) -> Decimal:
    """The price of what the quantity counts: one pack, or one base unit."""
    if not line.get("pack_id") and not line.get("price_has_vat"):
        return line["unit_price"]
    # Mushak 6.3 shows the price before VAT, and the stored line value is that.
    before_vat = line["line_total"] - line["vat_amount"]
    return (before_vat / line["pack_qty" if line.get("pack_id") else "qty"]).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
