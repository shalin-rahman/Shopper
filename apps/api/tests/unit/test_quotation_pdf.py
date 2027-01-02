"""The printed quotation."""
from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import uuid4

import pytest

from schemas.quotation import QuotationOut
from services.quotation_pdf import quotation_content, quotation_pdf
from services.statement_pdf import _Paper


def _quotation(**changes) -> QuotationOut:
    return QuotationOut(**{
        "id": uuid4(), "quotation_no": "QT-270102-1", "customer_name_en": "Karim", "customer_name_bn": "করিম",
        "customer_phone": "01700000000",
        "lines": [
            {"name_en": "Rice", "name_bn": "চাল", "unit": "kg", "qty": "1.500", "price": "80", "vat_rate_pct": "0",
             "amount": "120"},
            {"name_en": "Soap", "name_bn": "সাবান", "unit": "pcs", "qty": "24", "pack_id": uuid4(), "pack_qty": "2",
             "pack_name_en": "box", "pack_name_bn": "বাক্স", "price": "300", "vat_rate_pct": "7.50", "amount": "600"},
            {"description": "Delivery", "qty": "1", "price": "50", "vat_rate_pct": "0", "amount": "50"},
        ],
        "subtotal": "770", "discount": "20", "total_vat": "45", "rounding": "0", "total_amount": "795",
        "prices_include_vat": False, "terms": "Cash on delivery", "valid_until": date(2027, 1, 9), "expired": False,
        "created_at": datetime(2027, 1, 2, 20, 0, tzinfo=timezone.utc), **changes,
    })


def test_the_paper_says_what_was_quoted():
    head, rows, sums = quotation_content(_quotation(), _Paper(False))

    assert head[0] == "Quotation: QT-270102-1"
    assert any("Karim" in line for line in head)
    assert [row[1] for row in rows] == ["Item", "Rice", "Soap", "Delivery"]
    assert rows[1][2] == "1.5 kg"
    assert rows[2][2] == "2 box (24 pcs)"
    assert rows[2][4] == "7.5"
    assert [name for name, _ in sums] == ["Subtotal", "Discount", "VAT", "Total"]


def test_vat_inside_the_prices_is_told_after_the_total():
    _, _, sums = quotation_content(_quotation(prices_include_vat=True, total_amount=Decimal("750")), _Paper(False))

    assert [name for name, _ in sums] == ["Subtotal", "Discount", "Total", "VAT included"]


@pytest.mark.parametrize("bn", [False, True])
def test_the_pdf_is_made_for_a_shop_that_filled_in_nothing(bn):
    assert quotation_pdf(_quotation(), {}, "shop", bn).startswith(b"%PDF")
