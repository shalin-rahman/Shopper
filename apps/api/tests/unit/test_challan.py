"""The delivery challan carries quantities and no prices."""

from datetime import datetime, timezone
from decimal import Decimal

from routers.receipts import Sale, challan_content, challan_pdf

SALE = Sale(
    invoice={
        "invoice_no": "INV-7", "created_at": datetime(2026, 1, 2, tzinfo=timezone.utc),
        "delivery_address": "Sirajdikhan bazar", "delivered_by": "Rahim",
        "total_amount": Decimal("987.65"), "terms": "Pay 500.00 first",
    },
    buyer={"buyer_name_en": "Karim Store", "phone": "01700000000"},
    lines=[{
        "name_en": "Soap", "name_bn": "সাবান", "description": "Soap", "unit": "pcs", "pack_id": None,
        "qty": Decimal("3.000"), "unit_price": Decimal("329.22"), "line_total": Decimal("987.65"),
        "vat_amount": Decimal("0.00"),
    }],
    shop={"legal_title_en": "Demo"}, subdomain="demo", cashier=None,
)


def test_challan_holds_no_amount():
    head, rows = challan_content(SALE, False)
    said = " ".join([*head, *(cell for row in rows for cell in row)])
    assert "Sirajdikhan bazar" in said and "Rahim" in said
    assert rows[1] == ["1", "Soap", "3 pcs"]
    for amount in ("987", "329", "500.00"):
        assert amount not in said


def test_challan_prints_in_both_languages():
    for bn in (False, True):
        assert challan_pdf(SALE, bn).startswith(b"%PDF")
