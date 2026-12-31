"""Prices that include VAT: what the customer pays is the price, and the books still get net + VAT."""

from decimal import Decimal as D
from decimal import Decimal
from uuid import uuid4

from routers.pos import OfflinePunchOrder
from schemas.invoice import InvoiceLineCreate
from services.invoice_lines import _calculate_invoice_totals


def lines(*rows):
    return [
        InvoiceLineCreate(description="x", qty=D(q), unit_price=D(p), vat_rate_pct=D(r))
        for q, p, r in rows
    ]


def test_the_total_is_the_price():
    subtotal, vat, total, out = _calculate_invoice_totals(lines(("1", "100", "15")), inclusive=True)
    assert (subtotal, vat, total) == (D("86.96"), D("13.04"), D("100.00"))
    assert out[0]["line_total"] == D("100.00")


def test_a_discount_comes_off_the_price_and_is_stored_before_vat():
    subtotal, vat, total, out = _calculate_invoice_totals(
        lines(("2", "57.50", "15"), ("1", "10", "0")), D("12.50"), inclusive=True
    )
    assert total == D("112.50")
    discount = sum(line["discount_share"] for line in out)
    assert subtotal + vat - discount == total
    # Value before VAT less the discount share is what VAT was worked out on.
    taxable = out[0]["line_total"] - out[0]["vat_amount"] - out[0]["discount_share"]
    assert abs(taxable * D("0.15") - out[0]["vat_amount"]) <= D("0.01")


def test_a_till_order_with_vat_in_its_prices_is_stored_net():
    order = OfflinePunchOrder.model_validate({
        "id": "o1", "orderNumber": "T-1", "subtotal": "125.00", "discount": "12.50", "taxAmount": "14.67",
        "total": "112.50", "vatAfterDiscount": True, "pricesIncludeVat": True,
        "items": [
            {"productId": str(uuid4()), "productName": "A", "quantity": "1", "unitPrice": "100",
             "vatRatePct": "15", "vatAmount": "11.74"},
            {"productId": str(uuid4()), "productName": "B", "quantity": "1", "unitPrice": "25",
             "vatRatePct": "15", "vatAmount": "2.93"},
        ],
    })
    lines = order.stored_lines()
    net = sum(net for net, _ in lines)
    share = sum(share for _, share in lines)
    assert net == Decimal("108.70")
    assert net - share + Decimal("14.67") == order.total
