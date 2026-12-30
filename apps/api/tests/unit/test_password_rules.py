"""V27: common passwords and ones equal to the user name or shop address are refused."""

import pytest
from fastapi import HTTPException

from services.password_rules import WEAK_PASSWORD, refuse_weak_password


@pytest.mark.parametrize("password", ["password", "PassWord123", "12345678", "qwertyuiop"])
def test_common_password_is_refused(password):
    with pytest.raises(HTTPException) as exc:
        refuse_weak_password(password, "rina", "acme")
    assert (exc.value.status_code, exc.value.detail) == (422, WEAK_PASSWORD)


@pytest.mark.parametrize("password", ["Rina.Akter", "karim-store"])
def test_password_equal_to_name_or_shop_address_is_refused(password):
    with pytest.raises(HTTPException):
        refuse_weak_password(password, "rina.akter", "karim-store")


def test_good_password_is_accepted():
    refuse_weak_password("nodi-r-pare-bari", "rina", "acme")
    refuse_weak_password("আমার-দোকান-২০২৬", "rina", "acme")


def test_registration_refuses_a_common_password(client):
    body = {
        "subdomain": "weakshop", "company_name_en": "W", "company_name_bn": "W",
        "admin_username": "owner1", "admin_password": "password123", "terms_version": _terms(),
    }
    r = client.post("/v1/tenant/register", json=body)
    assert (r.status_code, r.json()["detail"]) == (422, WEAK_PASSWORD)


def _terms() -> str:
    from typing import get_args

    from routers.registration import TermsVersion

    return get_args(TermsVersion)[0]
