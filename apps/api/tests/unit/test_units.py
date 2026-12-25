"""Quantities by unit, and what a line costs (U1). line_money.json is also the table for the till and the web."""

from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from services.invoice_lines import _calculate_invoice_totals
from routers.pos import parse_offline_punch_orders
from schemas import InvoiceLineCreate, ProductCreate
from services.units import allows_decimal, check_qty, format_qty, line_money, require_qty

TABLE = json.loads((Path(__file__).parent / "line_money.json").read_text(encoding="utf-8"))
ids = [f"{row['qty']} x {row['unit_price']}" for row in TABLE]
PRODUCT = "11111111-1111-4111-8111-111111111111"


def _order(quantity, unit_price="10.00", subtotal="10.00", vat="0", rate="0"):
    return {
        "id": "L1", "orderNumber": "POS-1", "subtotal": subtotal, "taxAmount": vat,
        "total": str(Decimal(subtotal) + Decimal(vat)),
        "items": [{"productId": PRODUCT, "productName": "Rice", "quantity": quantity, "unitPrice": unit_price,
                   "vatRatePct": rate, "vatAmount": vat}],
    }


@pytest.mark.parametrize("unit", ["kg", "KG", " Kg ", "g", "gm", "gram", "ltr", "L", "litre", "liter", "ml", "m",
                                  "meter", "metre", "ft", "feet", "yard", "goj", None,
                                  "কেজি", " কেজি ", "কে.জি.", "কিলো", "কিলোগ্রাম", "গ্রাম", "লিটার", "মিলি",
                                  "মিলিলিটার", "মিটার", "ফুট", "ফিট", "গজ",
                                  # The same word with its vowel sign typed as two characters.
                                  "কিল\u09c7\u09be"])
def test_weighed_units_take_up_to_three_decimals(unit):
    assert allows_decimal(unit)
    for qty in ("1", "1.5", "0.333", "1.2550", "0"):
        check_qty(unit, Decimal(qty))
    with pytest.raises(ValueError, match="at most 3 decimals"):
        check_qty(unit, Decimal("1.2555"))


@pytest.mark.parametrize("unit", ["pcs", "box", "dozen", "hali", "pkt", "", "পিস", "টি", "হালি", "ডজন", "প্যাকেট"])
def test_other_units_take_whole_numbers(unit):
    assert not allows_decimal(unit)
    for qty in ("1", "2.000", "1E+2", "0"):
        check_qty(unit, Decimal(qty))
    with pytest.raises(ValueError, match="whole number"):
        check_qty(unit, Decimal("1.5"))


@pytest.mark.parametrize("qty", ["100000000000000", "1E+999999"])
def test_a_quantity_the_database_cannot_hold_is_refused(qty):
    with pytest.raises(ValueError, match="too large"):
        check_qty("kg", Decimal(qty))
    assert parse_offline_punch_orders([_order(qty)])[0] == []


def test_a_route_answers_422_but_lets_everything_that_is_left_go_back():
    with pytest.raises(HTTPException) as refused:
        require_qty("pcs", Decimal("1.5"))
    assert refused.value.status_code == 422
    # Sold as 1.5 before the rule, or before the unit was changed.
    require_qty("pcs", Decimal("1.5"), left=Decimal("1.5000"))
    with pytest.raises(HTTPException):
        require_qty("pcs", Decimal("0.5"), left=Decimal("1.5"))


@pytest.mark.parametrize(("qty", "text"), [
    ("1.5000", "1.5"), ("2.0000", "2"), ("100", "100"), ("0.333", "0.333"), ("1E+2", "100"), ("-3.5000", "-3.5"),
])
def test_papers_print_a_quantity_without_empty_decimals(qty, text):
    assert format_qty(Decimal(qty)) == text


@pytest.mark.parametrize("row", TABLE, ids=ids)
def test_a_line_costs_the_same_on_an_invoice_and_at_the_till(row):
    amount, vat = Decimal(row["amount"]), Decimal(row["vat"])
    assert str(line_money(Decimal(row["qty"]), Decimal(row["unit_price"]))) == row["amount"]

    line = InvoiceLineCreate(description="x", **{k: row[k] for k in ("qty", "unit_price", "vat_rate_pct")})
    subtotal, total_vat, total, [made] = _calculate_invoice_totals([line])
    assert (subtotal, total_vat, total, made["line_total"]) == (amount, vat, amount + vat, amount + vat)

    if amount:
        [order], rejected = parse_offline_punch_orders(
            [_order(row["qty"], row["unit_price"], row["amount"], row["vat"], row["vat_rate_pct"])])
        assert not rejected
        assert (order.items[0].amount, order.items[0].line_total) == (amount, amount + vat)


@pytest.mark.parametrize("quantity", [1, 1.0, "1", "1.000"])
def test_the_till_may_send_a_number_or_a_text(quantity):
    [order], rejected = parse_offline_punch_orders([_order(quantity)])
    assert not rejected and order.items[0].quantity == 1


@pytest.mark.parametrize("quantity", [0, -1, "0", "NaN", "Infinity", "", "x", None, True])
def test_the_till_may_not_send_anything_else(quantity):
    orders, [rejected] = parse_offline_punch_orders([_order(quantity)])
    assert orders == [] and "quantity" in str(rejected["error"])


def test_opening_stock_follows_the_unit():
    assert ProductCreate(sku="A", name_en="A", name_bn="A", unit="kg", stock_quantity="1.5").stock_quantity == Decimal("1.5")
    with pytest.raises(ValidationError, match="whole number"):
        ProductCreate(sku="A", name_en="A", name_bn="A", stock_quantity="1.5")
