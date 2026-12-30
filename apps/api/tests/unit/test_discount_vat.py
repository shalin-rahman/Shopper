"""VAT is worked out on the price after the bill discount (D44). The web and the
till run the same table: discount_vat.json."""

import json
from decimal import Decimal
from pathlib import Path

import pytest

from schemas.invoice import InvoiceLineCreate
from services.invoice_lines import _calculate_invoice_totals

CASES = json.loads((Path(__file__).parent / "discount_vat.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("case", CASES, ids=[c["name"] for c in CASES])
def test_shared_table(case):
    lines = [
        InvoiceLineCreate(
            product_id="00000000-0000-0000-0000-000000000001",
            description="x", qty=Decimal(line["qty"]), unit_price=Decimal(line["unit_price"]),
            vat_rate_pct=Decimal(line["vat_rate_pct"]),
        )
        for line in case["lines"]
    ]
    _, total_vat, total, processed = _calculate_invoice_totals(lines, Decimal(case["discount"]), 2)
    assert [p["discount_share"] for p in processed] == [Decimal(x["share"]) for x in case["lines"]]
    assert [p["vat_amount"] for p in processed] == [Decimal(x["vat"]) for x in case["lines"]]
    assert total == Decimal(case["total"])
    assert total_vat == sum(Decimal(x["vat"]) for x in case["lines"])
