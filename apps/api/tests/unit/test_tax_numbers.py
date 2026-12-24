from decimal import Decimal

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from core.tax_numbers import tax_number
from schemas import CustomerCreate, CustomerUpdate, InvoiceBuyerUpdate, SupplierCreate
from services.buyer import buyer_number, number_line, require_number


@pytest.mark.parametrize("kind, typed, stored", [
    ("BIN", "000123456-0101", "0001234560101"),
    ("BIN", " ০০০১২৩৪৫৬০১০১ ", "0001234560101"),
    ("NID", "1234567890", "1234567890"),
    ("NID", "1234567890123", "1234567890123"),
    ("NID", "১২৩৪৫৬৭৮৯০১২৩৪৫৬৭", "12345678901234567"),
    ("TIN", "1234 5678 9012", "123456789012"),
    ("TIN", "  ", None),
    ("BIN", None, None),
])
def test_a_typed_number_becomes_plain_digits(kind, typed, stored):
    assert tax_number(kind, typed) == stored


@pytest.mark.parametrize("kind, typed", [
    ("BIN", "123456789012"), ("BIN", "12345678901234"), ("NID", "12345678901"), ("TIN", "1234567890123"),
    ("BIN", "00012345601A1"), ("BIN", "٠٠٠١٢٣٤٥٦٠١٠١"),
])
def test_a_wrong_number_is_refused(kind, typed):
    with pytest.raises(ValueError, match=f"{kind} must have"):
        tax_number(kind, typed)


@pytest.mark.parametrize("model", [CustomerCreate, SupplierCreate])
def test_forms_check_the_number(model):
    assert model(code="C", name_en="C", nid="১২৩৪৫৬৭৮৯০").nid == "1234567890"
    with pytest.raises(ValidationError):
        model(code="C", name_en="C", bin="123")


def test_an_empty_number_clears_and_a_missing_one_stays():
    assert CustomerUpdate(bin="").model_fields_set == {"bin"}
    assert CustomerUpdate(phone="1").model_fields_set == {"phone"}


def test_filling_in_a_buyer_needs_a_number():
    with pytest.raises(ValidationError):
        InvoiceBuyerUpdate(name="Rahim", bin=" ")


def test_only_sales_from_200000_need_a_number():
    require_number(Decimal("199999.99"), None)
    require_number(Decimal("200000"), {"buyer_nid": "1234567890"})
    for buyer in (None, {"buyer_bin": None}, {"buyer_bin": ""}):
        with pytest.raises(HTTPException) as refused:
            require_number(Decimal("200000"), buyer)
        assert refused.value.status_code == 400


def test_the_bin_is_the_number_of_a_buyer_with_several():
    buyer = {"buyer_bin": "0001234560101", "buyer_nid": "1234567890"}
    assert buyer_number(buyer) == "0001234560101"
    assert number_line(buyer) == "BIN: 0001234560101"
    assert number_line({"buyer_nid": "1234567890"}, bn=True) == "এনআইডি: 1234567890"
    assert number_line({}) == ""
