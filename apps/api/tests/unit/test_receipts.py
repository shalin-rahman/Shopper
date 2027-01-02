"""The receipt of a sale: what it says, and that every row fits the paper."""

import re
from datetime import UTC, datetime
from decimal import Decimal as D

import pytest

from routers import receipts
from services import statement_pdf

SHOP = {"legal_title_en": "Rahim Store", "legal_title_bn": "রহিম স্টোর", "address_en": "12 Road", "bin": "000123456-0101"}
BUYER = {"buyer_name_en": "Karim", "buyer_name_bn": None, "buyer_address_en": None, "buyer_address_bn": None,
         "phone": "017", "buyer_bin": None, "buyer_nid": None}


def _line(name="Rice", qty="1", price="100.00", vat="15.00", **more):
    amount = D(more.pop("amount", None) or price)
    return {"name_en": name, "name_bn": "চাল", "description": name, "sku": "S1", "unit": "kg", "qty": D(qty),
            "unit_price": D(price), "vat_amount": D(vat), "line_total": amount + D(vat), "pack_id": None, **more}


def _sale(*lines, **more):
    invoice = {
        "invoice_no": "INV-1", "created_at": datetime(2026, 12, 1, 6, 5, tzinfo=UTC), "subtotal": D("100.00"),
        "discount": D("10.00"), "total_vat": D("15.00"), "rounding": D(0), "total_amount": D("105.00"),
        "amount_paid": D("60.00"), "balance_due": D("45.00"), **more,
    }
    return receipts.Sale(invoice, BUYER, list(lines) or [_line()], SHOP, "rahim", "Salma Begum")


def _rows(sale, bn=False):
    return receipts.receipt_text(sale, bn).splitlines()


def _row(rows, start):
    [row] = [row for row in rows if row.startswith(start)]
    return row.split()


def test_money_has_two_decimals_and_the_line_is_without_vat():
    rows = _rows(_sale(_line(qty="0.333", price="89.50", amount="29.80", vat="4.47")))
    assert _row(rows, "Rice") == ["Rice", "0.333", "89.50", "29.80"]


@pytest.mark.parametrize("line", [
    _line(qty="123.456", price="99999.99", amount="999999.99"),
    _line(name="A very long product name", qty="1234567.123", amount="321.00"),
    _line(price="12345678.99", amount="123456789.99"),
    _line(name="Soap", qty="1440", pack_id=1, pack_name_en="large carton", pack_name_bn="বড় কার্টন", pack_qty=D(12),
          amount="1560"),
])
def test_every_row_keeps_to_the_paper_with_the_amount_at_the_right(line):
    for bn in (False, True):
        rows = _rows(_sale(line), bn)
        assert max(map(len, rows)) <= receipts.COLS
        amount = f"{line['line_total'] - line['vat_amount']:.2f}"
        assert [len(row) for row in rows if row.endswith(" " + amount)] == [receipts.COLS]


@pytest.mark.parametrize("months, sold, en, bn", [
    (12, datetime(2026, 12, 1, 6, 5, tzinfo=UTC), "Warranty: 12 months, until 2027-12-01",
     "ওয়ারেন্টি: 12 মাস, 2027-12-01 পর্যন্ত"),
    # 31 January in Dhaka, while it is still the 30th in UTC; February has no 31st.
    (1, datetime(2027, 1, 30, 20, 0, tzinfo=UTC), "Warranty: 1 month, until 2027-02-28",
     "ওয়ারেন্টি: 1 মাস, 2027-02-28 পর্যন্ত"),
    (600, datetime(2026, 12, 1, 6, 5, tzinfo=UTC), "Warranty: 600 months, until 2076-12-01",
     "ওয়ারেন্টি: 600 মাস, 2076-12-01 পর্যন্ত"),
])
def test_the_warranty_is_under_its_line(months, sold, en, bn):
    sale = _sale(_line(warranty_months=months), created_at=sold)
    for text, is_bn in ((en, False), (bn, True)):
        rows = _rows(sale, is_bn)
        assert rows[rows.index(f"  {text}") - 1].startswith("চাল" if is_bn else "Rice")
        assert max(map(len, rows)) <= receipts.COLS


@pytest.mark.parametrize("months", [None, 0])
def test_no_warranty_leaves_no_row(months):
    sale = _sale(_line(warranty_months=months))
    assert "Warranty" not in receipts.receipt_text(sale, False)
    assert "ওয়ারেন্টি" not in receipts.receipt_text(sale, True)


def test_the_totals_add_up_on_paper():
    rows = _rows(_sale())
    figures = {row.split(":")[0]: D(row.split()[-1]) for row in rows if re.match(r"[A-Z ]+:  ", row)}
    assert figures == {
        "SUBTOTAL": 100, "DISCOUNT": -10, "TOTAL VAT": 15, "TOTAL": 105, "PAID": 60, "DUE": 45,
    }
    assert "Cashier: Salma Begum" in rows and "Date: 2026-12-01 12:05" in rows


def test_no_discount_and_no_cashier_leave_no_row():
    sale = _sale(discount=D(0))._replace(cashier=None)
    for bn, words in ((False, ("DISCOUNT", "Cashier")), (True, ("ছাড়", "ক্যাশিয়ার"))):
        text = receipts.receipt_text(sale, bn)
        assert not any(word in text for word in words)
        assert all(word in receipts.receipt_text(_sale(), bn) for word in words)


@pytest.mark.parametrize("bn, words", [
    (False, ("Rahim Store", "Warranty: 6 months, until 2027-06-01", "Cashier: Salma Begum", "Discount", "-10.00", "Paid", "60.00", "Due", "45.00")),
    (True, ("রহিম স্টোর", "ওয়ারেন্টি: ৬ মাস, ২০২৭-০৬-০১ পর্যন্ত", "ক্যাশিয়ার: Salma Begum", "ছাড়", "-১০.০০", "পরিশোধিত", "৬০.০০", "বকেয়া", "৪৫.০০")),
])
def test_the_a4_paper_says_the_same(monkeypatch, bn, words):
    if bn and statement_pdf._fonts() is None:
        pytest.skip("The Noto fonts are not installed")
    said = []
    write = statement_pdf._Paper.write
    monkeypatch.setattr(
        statement_pdf._Paper, "write", lambda self, text, *args, **kw: said.append(text) or write(self, text, *args, **kw))
    sale = _sale(_line(warranty_months=6))
    assert receipts.receipt_pdf(sale, bn).startswith(b"%PDF")
    assert set(words) <= set(said)


@pytest.mark.skipif(statement_pdf._fonts() is None, reason="The Noto fonts are not installed")
def test_the_bangla_paper_has_a_font_for_latin_letters_too():
    pdf = receipts.receipt_pdf(_sale(), True)
    assert b"+NotoSans-Regular" in pdf and b"+NotoSansBengali-Regular" in pdf


def test_a_long_sale_goes_on_to_more_pages():
    pdf = receipts.receipt_pdf(_sale(*[_line(name="Item & <b>")] * 90), False)
    assert len(re.findall(rb"/Type /Page\b", pdf)) > 1


@pytest.mark.parametrize("registered", [False, True])
@pytest.mark.parametrize("bn", [False, True])
def test_only_a_registered_shops_a4_paper_is_the_mushak_form(monkeypatch, registered, bn):
    sale = _sale()._replace(shop={**SHOP, "vat_registered": registered})
    receipt = receipts.receipt_text(sale, bn)
    # The 80 mm paper is a plain receipt for every shop: it does not carry all the form asks for.
    assert ("রসিদ" if bn else "Receipt") in [row.strip() for row in receipt.splitlines()]
    assert "Mushak" not in receipt and "মূসক ৬.৩" not in receipt

    if bn and statement_pdf._fonts() is None:
        pytest.skip("The Noto fonts are not installed")
    said = []
    write = statement_pdf._Paper.write
    monkeypatch.setattr(
        statement_pdf._Paper, "write", lambda self, text, *args, **kw: said.append(text) or write(self, text, *args, **kw))
    receipts.receipt_pdf(sale, bn)
    form = "মূসক ৬.৩ - কর চালান" if bn else "Mushak 6.3 - Tax Invoice"
    plain = "চালান" if bn else "Invoice"
    assert (form in said, plain in said) == (registered, not registered)
    assert any("Mushak" in s or "মূসক ৬.৩" in s for s in said) is registered
