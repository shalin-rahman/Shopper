"""V27: tokens say who made them and for what."""

from datetime import datetime, timedelta, timezone

import jwt
import pytest

from conftest import _JWT_ALGORITHM, _JWT_SECRET, _make_token
from core import dependencies
from core.config import get_settings
from routers.auth import create_access_token


def _signed(**claims) -> str:
    base = {"sub": "x", "exp": datetime.now(timezone.utc) + timedelta(hours=1)}
    return jwt.encode({**base, **claims}, _JWT_SECRET, algorithm=_JWT_ALGORITHM)


def test_new_token_has_issuer_and_audience():
    payload = dependencies.decode_token(create_access_token({"sub": "x"}), get_settings())
    assert (payload["iss"], payload["aud"]) == (dependencies.TOKEN_ISSUER, dependencies.TOKEN_AUDIENCE)


@pytest.mark.parametrize("claims", [
    {"iss": "shopper", "aud": "other"},
    {"iss": "other", "aud": "shopper-api"},
    {"aud": "shopper-api"},
    {"iss": "shopper"},
])
def test_wrong_or_half_marked_token_is_refused(claims):
    with pytest.raises(jwt.InvalidTokenError):
        dependencies.decode_token(_signed(**claims), get_settings())


def test_wrong_audience_is_401(client):
    token = _signed(iss="shopper", aud="other")
    r = client.get("/v1/tenant/staff", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 401


def test_old_token_without_them_works_for_one_session_length(monkeypatch):
    old = _make_token()
    assert dependencies.decode_token(old, get_settings())["role"] == "admin"
    hours = get_settings().staff_session_hours
    monkeypatch.setattr(dependencies, "_STARTED", datetime.now(timezone.utc) - timedelta(hours=hours, seconds=1))
    with pytest.raises(jwt.InvalidTokenError):
        dependencies.decode_token(old, get_settings())
