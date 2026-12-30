"""A till sale with a bill discount: a till that says so has VAT after it (D44),
an older one is still accepted with VAT on the full value."""

import json
from decimal import Decimal
from pathlib import Path

import pytest
from pydantic import ValidationError

from routers.pos import OfflinePunchOrder

CASES = json.loads((Path(__file__).parent / "discount_vat.json").read_text(encoding="utf-8"))
MIXED = next(c for c in CASES if c["name"] == "mixed rates")


def _order(vats: list[str], **extra) -> dict:
    items = [
        {
            "productId": "00000000-0000-0000-0000-000000000001", "productName": "x",
            "quantity": line["qty"], "unitPrice": line["unit_price"],
            "vatRatePct": line["vat_rate_pct"], "vatAmount": vat,
        }
        for line, vat in zip(MIXED["lines"], vats, strict=True)
    ]
    tax = sum(Decimal(v) for v in vats)
    return {
        "id": "o1", "orderNumber": "ORD-1", "subtotal": "350", "discount": MIXED["discount"],
        "taxAmount": str(tax), "total": str(Decimal("350") + tax - Decimal(MIXED["discount"])),
        "paymentMethod": "cash", "items": items, **extra,
    }


def test_new_till_vat_is_after_the_discount():
    order = OfflinePunchOrder(**_order([line["vat"] for line in MIXED["lines"]], vatAfterDiscount=True))
    assert order.total == Decimal(MIXED["total"])
    assert order.discount_shares() == [Decimal(line["share"]) for line in MIXED["lines"]]


def test_old_till_is_accepted_as_the_customer_paid():
    order = OfflinePunchOrder(**_order(["15.00", "10.00", "0.00"]))
    assert order.total == Decimal("340.00")


@pytest.mark.parametrize("vats, extra", [
    (["15.00", "10.00", "0.00"], {"vatAfterDiscount": True}),
    (["13.50", "9.00", "0.00"], {}),
])
def test_vat_of_the_other_rule_is_refused(vats, extra):
    with pytest.raises(ValidationError, match="VAT amount does not match"):
        OfflinePunchOrder(**_order(vats, **extra))
