"""The address on a Mushak 6.3 (D46) and the 80 mm receipt that is one (D47)."""

from decimal import Decimal as D

import pytest

from routers import receipts
from services.shop_print import header_63, till_papers
from tests.unit.test_receipts import BUYER, SHOP, _line, _sale

SHOP_63 = {**SHOP, "vat_registered": True}
BRANCH = {"name": "Bazar", "address_en": "7 Bazar Road", "address_bn": None, "phone": "018", "is_main": False}
BIG = {"total_amount": D("25000.01")}
FULL_BUYER = {**BUYER, "buyer_address_en": "3 Lane", "buyer_bin": "000999888-0101"}


@pytest.mark.parametrize("choice,address,branch_row", [
    (None, "12 Road", True),
    ("registered_branch", "12 Road", True),
    ("registered", "12 Road", False),
    ("branch", "7 Bazar Road", False),
])
def test_the_address_the_shop_chose(choice, address, branch_row):
    settings = SHOP_63 if choice is None else {**SHOP_63, "address_on_63": choice}
    lines = header_63(settings, BRANCH)
    assert lines[0] == address
    assert any(line.startswith("Branch: Bazar") for line in lines) is branch_row
    assert "BIN: 000123456-0101" in lines


def _paper(shop=SHOP_63, buyer=BUYER, lines=(), bn=False, **invoice):
    sale = _sale(*lines, **invoice)._replace(shop=shop, registered=shop, buyer=buyer)
    return receipts.receipt_text(sale, bn)


def test_a_registered_shops_receipt_is_the_6_3():
    line = _line(vat_rate_pct=D("15.00"), discount_share=D("10.00"), vat="13.50")
    text = _paper(lines=(line,))
    assert "Mushak 6.3" in text and "Receipt" not in text
    assert "VAT 15% on 90.00: 13.50" in text and "103.50" in text
    assert "BIN: 000123456-0101" in text and "12 Road" in text
    assert "মূসক ৬.৩" in _paper(bn=True)


@pytest.mark.parametrize("changes", [
    {"vat_registered": False}, {"till_receipt_63": False}, {"bin": None}, {"address_en": None},
    {"legal_title_en": None, "legal_title_bn": None},
])
def test_off_or_a_particular_missing_is_a_plain_receipt(changes):
    text = _paper(shop={**SHOP_63, **changes})
    assert "Receipt" in text and "Mushak" not in text


def test_over_25000_the_buyer_must_be_named_with_address_and_bin():
    assert "Mushak 6.3" in _paper(total_amount=D("25000.00"))
    text = _paper(buyer=FULL_BUYER, **BIG)
    assert "Mushak 6.3" in text and "3 Lane" in text and "BIN: 000999888-0101" in text
    for missing in ("buyer_name_en", "buyer_address_en", "buyer_bin"):
        assert "Mushak" not in _paper(buyer={**FULL_BUYER, missing: None}, **BIG)


def test_every_row_of_a_6_3_keeps_to_the_paper():
    line = _line(qty="123.456", price="99999.99", amount="999999.99", vat="150000.00", vat_rate_pct=D("15.00"))
    for bn in (False, True):
        assert max(map(len, _paper(lines=(line,), bn=bn).splitlines())) <= receipts.COLS


def test_the_till_gets_the_6_3_header_only_when_it_can_print_one():
    papers = till_papers(SHOP_63, "rahim", BRANCH)
    assert papers["en"]["header_63"][0] == "12 Road"
    assert any(line.startswith("Branch") for line in papers["en"]["header_63"])
    for settings in (SHOP, {**SHOP_63, "till_receipt_63": False}, {**SHOP_63, "bin": None}):
        assert "header_63" not in till_papers(settings, "rahim", BRANCH)["en"]
