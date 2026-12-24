"""The statement paper: money as written in Bangladesh, who owes whom, and one font for each word."""

import re
from datetime import date
from decimal import Decimal
from uuid import UUID

import pytest

from schemas.party import StatementOut
from services import statement_pdf as paper


def test_money_has_lakh_commas_and_bangla_digits():
    text = paper._Paper(bn=False)
    assert [text.money(Decimal(n)) for n in ("0", "999.5", "1000", "123456.5", "12345678", "-250")] == [
        "0.00", "999.50", "1,000.00", "1,23,456.50", "1,23,45,678.00", "-250.00"]
    # What rounds to nothing has no minus.
    assert text.money(Decimal("-0.001")) == "0.00"
    assert text.money(Decimal("5"), unit=True) == "BDT 5.00"


def test_every_word_on_the_paper_has_both_languages():
    assert all(len(pair) == 2 and all(pair) for pair in paper._TEXT.values())


@pytest.mark.skipif(paper._fonts() is None, reason="The Noto fonts are not installed")
def test_a_word_is_never_shaped_with_two_fonts():
    text = paper._Paper(bn=True)
    assert text.money(Decimal("123456.5"), unit=True) == "৳ ১,২৩,৪৫৬.৫০"
    font = "NotoSansBengali-Regular"
    assert paper._marked("১,২৩,৪৫৬.৫০", font) == f'<font name="{font}">১,২৩,৪৫৬.৫০</font>'
    assert paper._marked("INV-1&2", font) == "INV-1&amp;2"
    # Bangla next to Latin letters is parted by a space.
    assert paper._marked("স্টোরABC", font) == f'<font name="{font}">স্টোর</font> ABC'


@pytest.mark.parametrize("closing, words", [("50", "owes"), ("-50", "owed"), ("0", None)])
@pytest.mark.parametrize("kind", ["customer", "supplier"])
def test_the_closing_line_says_who_owes(monkeypatch, kind, closing, words):
    written = []
    write = paper._Paper.write
    monkeypatch.setattr(paper._Paper, "write", lambda self, text, *a, **k: written.append(text) or write(self, text, *a, **k))
    amount = Decimal(closing)
    statement = StatementOut(
        party={"id": UUID(int=1), "code": "C1", "name_en": "A <b> & Co", "name_bn": "A"},
        date_from=date(2026, 12, 1), date_to=date(2026, 12, 24), opening=amount, lines=[], charged=0, credited=0,
        closing=amount,
    )
    assert paper.statement_pdf(statement, kind, {}, "demo", bn=False).startswith(b"%PDF")
    said = [text for text in written if re.search("owes the|Nothing is owed", text)]
    expected = f"{paper._TEXT[f'{kind}_{words}'][0]}: BDT 50.00" if words else "Nothing is owed"
    assert said == [expected]
