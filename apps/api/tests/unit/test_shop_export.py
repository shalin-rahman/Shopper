"""The shop's own download: no secrets, and no cell that a spreadsheet would run."""

import pytest

from services.secrets_box import SECRET_COLUMNS
from services.shop_export import is_secret, safe_cell


@pytest.mark.parametrize("value", ["=1+1", "@SUM(A1)", "+cmd|' /C calc'!A0", "-2+A1", "\t=1", "\r=1"])
def test_formula_becomes_text(value):
    assert safe_cell(value) == "'" + value


@pytest.mark.parametrize("value", [None, "", "রহিম", "+880 1711-000000", "-12.50", "a=b"])
def test_other_text_is_unchanged(value):
    assert safe_cell(value) == value


def test_secret_columns():
    assert all(is_secret(c) for c in (*SECRET_COLUMNS, "password_hash", "bkash_app_key", "reset_token"))
    assert not any(is_secret(c) for c in ("name_en", "prev_hash", "nagad_public_key", "phone"))
