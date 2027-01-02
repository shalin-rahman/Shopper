import json
from decimal import Decimal
from pathlib import Path

import pytest

from services.bangla_qr import _crc, parse, with_amount

# The till reads the same file (shopper-mobile/test/core/bangla_qr_test.dart).
TABLE = json.loads(Path(__file__).with_name("bangla_qr.json").read_text(encoding="utf-8"))


def test_the_check_code_is_crc16_ccitt_false():
    assert _crc("123456789") == "29B1"


@pytest.mark.parametrize("row", TABLE["good"], ids=lambda row: row["name"])
def test_the_bill_amount_goes_into_the_shop_qr(row):
    made = with_amount(row["text"], Decimal(row["amount"]))
    assert made == row["result"]
    fields = dict(parse(made))
    assert (fields["01"], fields["54"]) == ("12", f"{Decimal(row['amount']):.2f}")


@pytest.mark.parametrize("row", TABLE["bad"], ids=lambda row: row["name"])
def test_another_text_is_refused(row):
    with pytest.raises(ValueError):
        parse(row["text"])


def test_no_qr_for_nothing():
    with pytest.raises(ValueError):
        with_amount(TABLE["good"][0]["text"], Decimal(0))
