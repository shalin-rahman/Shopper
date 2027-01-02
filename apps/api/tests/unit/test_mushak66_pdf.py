"""The Mushak 6.6 certificate and the rules of its form."""
from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import uuid4

import pytest
from pydantic import ValidationError
from reportlab.lib.units import mm

from routers.vat_deductions import fiscal_year
from schemas.procurement import SupplierPaymentCreate
from schemas.vat_deduction import CertificateIssue, VatDeductionCreate, VatDeductionOut
from services.mushak66_pdf import _WIDTHS, mushak66_content, mushak66_pdf
from services.statement_pdf import _Paper

SHOP = {"legal_title_bn": "করিম স্টোর", "address_bn": "মুন্সীগঞ্জ", "bin": "0098765432109"}
LINE = {"invoice_no": "INV-9", "invoice_date": "2027-01-02", "value": "1150", "vat": "150", "deducted": "50"}


def _deduction(**changes) -> VatDeductionOut:
    return VatDeductionOut(**{
        "id": uuid4(), "payment_id": uuid4(), "payment_no": "VD-2026-27-0001", "supplier_id": uuid4(),
        "supplier_name_en": "Rahim Traders", "supplier_name_bn": "রহিম ট্রেডার্স", "supplier_bin": "0012345678901",
        "po_id": None, "po_no": None, "branch_id": None, "deducted_on": date(2027, 1, 2),
        "lines": [LINE, {**LINE, "invoice_no": "INV-10"}], "total_value": "2300", "total_vat": "300",
        "total_deducted": "100", "certificate_no": "VDS-2026-27-0001", "issued_on": date(2027, 1, 5),
        "deposit_method": "treasury_challan", "deposit_ref": "T-77", "deposited_on": date(2027, 1, 4),
        "cancelled": False, "created_at": datetime(2027, 1, 2, tzinfo=timezone.utc), **changes,
    })


def test_the_certificate_names_both_parties_and_each_invoice():
    paper = _Paper(True)
    head, rows, deposit = mushak66_content(_deduction(), SHOP, "shop", paper)
    text = "\n".join(head)
    for part in ("করিম স্টোর", "মুন্সীগঞ্জ", "0098765432109", "VDS-2026-27-0001", paper.day(date(2027, 1, 5))):
        assert part in text
    assert len(rows) == 4
    assert rows[1][1:5] == ["রহিম ট্রেডার্স", "0012345678901", "INV-9", paper.day(date(2027, 1, 2))]
    assert rows[1][5:] == [paper.money(n) for n in _amounts("1150", "150", "50")]
    assert rows[-1][5:] == [paper.money(n) for n in _amounts("2300", "300", "100")]
    assert "ট্রেজারি চালান" in deposit and "T-77" in deposit


def _amounts(*values):
    return [Decimal(value) for value in values]


@pytest.mark.parametrize("changes", [{}, {"cancelled": True}, {"deposit_method": "return_adjustment", "deposit_ref": None}])
def test_the_certificate_is_a_pdf(changes):
    assert mushak66_pdf(_deduction(**changes), SHOP, "shop").startswith(b"%PDF")
    assert mushak66_pdf(_deduction(**changes), {}, "shop").startswith(b"%PDF")


def test_a_total_in_crores_stays_on_one_line_and_the_table_on_the_page():
    paper = _Paper(True)
    assert sum(_WIDTHS) == 180
    for column, amount in ((5, "55555537.50"), (6, "8333330.85"), (7, "8333330.85")):
        # 6 points of cell padding.
        cell = paper.write(paper.money(Decimal(amount)), 8, bold=True)
        _, height = cell.wrap(_WIDTHS[column] * mm - 6, 1000)
        _, one_line = cell.wrap(1000, 1000)
        assert height == one_line, (column, amount)


def test_the_fiscal_year_starts_in_july():
    assert [fiscal_year(date(2026, 6, 30)), fiscal_year(date(2026, 7, 1)), fiscal_year(date(2027, 1, 2))] == [2025, 2026, 2026]


@pytest.mark.parametrize("lines", [
    [], [{**LINE, "deducted": "151"}], [{**LINE, "value": "150"}], [{**LINE, "deducted": "0"}],
    [{**LINE, "invoice_no": "  "}], [LINE, {**LINE, "invoice_no": "inv-9 "}], [LINE] * 51,
])
def test_lines_that_no_certificate_could_hold_are_refused(lines):
    with pytest.raises(ValidationError):
        VatDeductionCreate(request_id=uuid4(), supplier_id=uuid4(), lines=lines)


def test_a_challan_or_transfer_needs_its_number():
    day = {"deposited_on": "2027-01-02"}
    assert CertificateIssue(deposit_method="return_adjustment", **day).deposit_ref is None
    for ref in (None, "  "):
        with pytest.raises(ValidationError):
            CertificateIssue(deposit_method="treasury_challan", deposit_ref=ref, **day)


def test_the_payment_form_cannot_send_a_deduction():
    with pytest.raises(ValidationError):
        SupplierPaymentCreate(supplier_id=uuid4(), payment_no="1", amount="5", payment_method="vat_deducted")
