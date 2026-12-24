"""Quantities by unit (D10): weighed and measured goods sell in parts, all others in whole numbers."""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal
from unicodedata import normalize

from fastapi import HTTPException

WEIGHED_UNITS = frozenset(
    "kg g gm gram ltr l litre liter ml m meter metre ft feet yard goj"
    " কেজি কে.জি. কিলো কিলোগ্রাম গ্রাম লিটার মিলি মিলিলিটার মিটার ফুট ফিট গজ".split()
)
# Quantities are stored as NUMERIC(18, 4).
QTY_LIMIT = Decimal(10) ** 14


def allows_decimal(unit: str | None) -> bool:
    """None is a line without a product, such as 1.5 hours of repair.

    NFC, because keyboards write some Bangla vowel signs as one character or as two.
    """
    return unit is None or normalize("NFC", unit).strip().lower() in WEIGHED_UNITS


def check_qty(unit: str | None, qty: Decimal) -> None:
    """Raise ValueError when goods in this unit cannot have this quantity."""
    if abs(qty) >= QTY_LIMIT:
        raise ValueError("The quantity is too large")
    if allows_decimal(unit):
        if qty != round(qty, 3):
            raise ValueError(f"A quantity can have at most 3 decimals, not {qty}")
    elif qty != round(qty, 0):
        raise ValueError(f"A quantity in {unit or 'this unit'} must be a whole number, not {format_qty(qty)}")


def require_qty(unit: str | None, qty: Decimal, left: Decimal | None = None) -> None:
    """check_qty for a route: 422.

    `left` is what a return may still bring back. All of it is always accepted: it may have been sold
    in parts before this rule, or before the product got another unit.
    """
    if left is not None and qty == left:
        return
    try:
        check_qty(unit, qty)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


def line_money(qty: Decimal, unit_price: Decimal) -> Decimal:
    """A sale line before VAT, in whole paisa. The till and the web round the same way."""
    return (qty * unit_price).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def format_qty(qty: Decimal) -> str:
    """As printed: 1.5 and 2, not 1.5000 and 2.0000."""
    return f"{Decimal(qty).normalize():f}"
