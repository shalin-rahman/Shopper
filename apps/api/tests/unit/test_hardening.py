"""The checks at the start of the API and at sign-in (V18)."""

import hashlib
import hmac
import json
import logging
import sys
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from uuid import UUID

import bcrypt
import jwt
import pytest
from fastapi import HTTPException

import main
from core.config import Settings, get_settings
from core.superuser import SUPERUSER_ROLE
from routers import auth
from routers.admin import _is_superuser_token
from services import checkout_link

STRONG = "x" * 32
OWNER_HASH = bcrypt.hashpw(b"owner-pass", bcrypt.gensalt(4)).decode()
INVOICE = UUID("22222222-2222-4222-8222-222222222222")
TENANT = UUID("11111111-1111-4111-8111-111111111111")


def _settings(**overrides):
    values = {
        "testing": False,
        "jwt_secret_key": STRONG,
        "superuser_username": "testowner",
        "superuser_password_hash": OWNER_HASH,
        "allow_tenant_override": False,
        "platform_root_domain": "",
        "shopper_admin_api_key": None,
        "cors_allow_origins": "",
    }
    return Settings(_env_file=None, **{**values, **overrides})


# Start checks


def test_testing_is_refused_on_a_real_domain():
    with pytest.raises(RuntimeError, match="TESTING"):
        _settings(testing=True, platform_root_domain="shop.example").assert_safe_for_runtime()


@pytest.mark.parametrize("domain", ["", "localhost", " LocalHost "])
def test_testing_is_fine_without_a_real_domain(domain):
    _settings(testing=True, platform_root_domain=domain).assert_safe_for_runtime()


async def test_the_start_itself_refuses_testing_on_a_real_domain(monkeypatch):
    monkeypatch.setattr(main, "get_settings", lambda: _settings(testing=True, platform_root_domain="shop.example"))
    root = logging.getLogger()
    monkeypatch.setattr(root, "handlers", root.handlers)
    monkeypatch.setattr(root, "level", root.level)
    monkeypatch.setattr(main.app.state, "settings", None, raising=False)
    with pytest.raises(RuntimeError, match="TESTING"):
        async with main.lifespan(main.app):
            pass


@pytest.mark.parametrize("origins", ["*", " * ", "https://a.example, *"])
def test_open_cors_is_refused_on_a_real_domain(origins):
    with pytest.raises(RuntimeError, match="CORS_ALLOW_ORIGINS"):
        _settings(cors_allow_origins=origins, platform_root_domain="shop.example").assert_safe_for_runtime()


@pytest.mark.parametrize(
    "origins, domain, expected",
    [
        ("", "shop.example", []),
        ("https://a.example, https://b.example", "shop.example", ["https://a.example", "https://b.example"]),
        ("", "", ["*"]),
        ("", "localhost", ["*"]),
        ("*", "", ["*"]),
    ],
)
def test_the_sites_that_may_call_the_api(origins, domain, expected):
    settings = _settings(cors_allow_origins=origins, platform_root_domain=domain)
    settings.assert_safe_for_runtime()
    assert settings.cors_origins_list() == expected


def test_a_short_admin_key_is_refused():
    with pytest.raises(RuntimeError, match="SHOPPER_ADMIN_API_KEY"):
        _settings(shopper_admin_api_key="k" * 31).assert_safe_for_runtime()


@pytest.mark.parametrize("key", [None, "", "k" * 32])
def test_no_admin_key_or_a_long_one_is_fine(key):
    _settings(shopper_admin_api_key=key).assert_safe_for_runtime()


def test_tenant_override_is_refused_on_a_real_domain():
    with pytest.raises(RuntimeError, match="ALLOW_TENANT_OVERRIDE"):
        _settings(allow_tenant_override=True, platform_root_domain="shop.example").assert_safe_for_runtime()


@pytest.mark.parametrize("domain", ["", "localhost"])
def test_tenant_override_is_fine_in_development(domain):
    _settings(allow_tenant_override=True, platform_root_domain=domain).assert_safe_for_runtime()


# Tokens


def _get_products(client, **changes):
    s = get_settings()
    claims = {
        "sub": "00000000-0000-0000-0000-000000000000",
        "uid": "00000000-0000-0000-0000-000000000000",
        "tid": "00000000-0000-0000-0000-000000000000",
        "role": "admin",
        "exp": datetime.now(timezone.utc) + timedelta(minutes=5),
        **changes,
    }
    claims = {k: v for k, v in claims.items() if v is not None}
    token = jwt.encode(claims, s.jwt_secret_key, algorithm=s.jwt_algorithm)
    return client.get(
        "/v1/tenant/products", headers={"X-Shopper-Tenant": "demo", "Authorization": f"Bearer {token}"}
    ).status_code


@pytest.mark.parametrize("claim, status", [("exp", 401), ("sub", 401), ("tid", 403)])
def test_a_token_without_a_needed_claim_is_refused(client, claim, status):
    assert _get_products(client, **{claim: None}) == status


def test_a_whole_token_is_accepted(client):
    assert _get_products(client) != 401


def test_a_new_token_names_its_user():
    s = get_settings()
    token = auth.create_access_token({"uid": "u-1", "tid": "t-1", "role": "admin"})
    assert jwt.decode(token, s.jwt_secret_key, algorithms=[s.jwt_algorithm], audience="shopper-api")["sub"] == "u-1"


def test_a_platform_token_without_exp_is_refused():
    s = get_settings()
    claims = {"sub": "testowner", "role": SUPERUSER_ROLE, "scope": "platform"}
    assert not _is_superuser_token(jwt.encode(claims, s.jwt_secret_key, algorithm=s.jwt_algorithm), s)
    claims["exp"] = datetime.now(timezone.utc) + timedelta(minutes=5)
    assert _is_superuser_token(jwt.encode(claims, s.jwt_secret_key, algorithm=s.jwt_algorithm), s)


# Sign-in


class _Ctx:
    tenant_id = TENANT
    dedicated_db = object()
    request = None

    def __init__(self, row):
        self.row = row

    @asynccontextmanager
    async def transaction(self):
        yield self

    async def fetchrow(self, sql, *args):
        return self.row


class _Attempt:
    async def succeeded(self):
        pass


@pytest.mark.parametrize("known", [True, False])
async def test_a_known_and_an_unknown_name_cost_one_password_check(monkeypatch, known):
    row = {"id": TENANT, "username": "rahim", "password_hash": auth.pwd_context.hash("right"), "role": "admin"}
    checked = []
    real = auth.pwd_context.verify

    def verify(password, hashed):
        checked.append(hashed)
        return real(password, hashed)

    async def start(*args):
        return _Attempt()

    monkeypatch.setattr(auth.pwd_context, "verify", verify)
    monkeypatch.setattr(auth.login_limit, "start", start)
    with pytest.raises(HTTPException) as refused:
        await auth.login(_Ctx(row if known else None), auth.LoginBody(username="rahim", password="wrong"))
    assert refused.value.status_code == 401
    assert len(checked) == 1
    # The same bcrypt cost, or the time still tells the two apart.
    assert checked[0].split("$")[2] == row["password_hash"].split("$")[2]


@pytest.mark.parametrize("path", ["/v1/tenant/auth/login", "/v1/admin/login"])
@pytest.mark.parametrize("field", ["username", "password"])
def test_a_name_or_password_over_128_characters_is_refused(client, path, field):
    body = {"username": "a", "password": "b", field: "x" * 129}
    r = client.post(path, json=body, headers={"X-Shopper-Tenant": "demo"})
    assert r.status_code == 422


# Log lines


def _line(record):
    main.RequestContextFilter().filter(record)
    text = main.JsonFormatter().format(record)
    assert "\n" not in text
    return json.loads(text)


def test_a_newline_and_a_quote_give_one_valid_json_line():
    line = _line(logging.LogRecord("t", logging.INFO, "f", 1, 'a "b"\n%s', ("দোকান\r\n",), None))
    assert line["message"] == 'a "b"\nদোকান\r\n'
    assert line["level"] == "INFO"
    assert set(line) == {"timestamp", "level", "message", "tenant_id", "trace_id"}


def test_a_traceback_stays_in_the_same_line():
    try:
        raise ValueError('bad "value"')
    except ValueError:
        record = logging.LogRecord("t", logging.ERROR, "f", 1, "failed", (), sys.exc_info())
    assert 'ValueError: bad "value"' in _line(record)["exception"]


# Body size


def _login(client, content):
    return client.post(
        "/v1/tenant/auth/login",
        content=content,
        headers={"X-Shopper-Tenant": "demo", "Content-Type": "application/json"},
    ).status_code


def test_a_body_over_2_mb_is_413(client):
    assert _login(client, b"x" * (2 * 1024 * 1024 + 1)) == 413


def test_a_body_over_2_mb_without_a_length_is_413(client):
    assert _login(client, (b"x" * 1024 * 1024 for _ in range(3))) == 413


def test_a_body_of_2_mb_reaches_the_route(client):
    good = b'{"username": "a", "password": "b"}'
    assert _login(client, good + b" " * (2 * 1024 * 1024 - len(good))) == 200
    assert _login(client, iter([good[:9], good[9:]])) == 200


# Checkout links


def _old_signature(expires):
    return hmac.new(STRONG.encode(), f"checkout|{TENANT}|{INVOICE}|{expires}".encode(), hashlib.sha256).hexdigest()


def test_an_old_and_a_new_checkout_link_both_work():
    now = datetime(2026, 12, 29, tzinfo=timezone.utc)
    expires = int((now + timedelta(days=30)).timestamp())
    new = checkout_link.sign_checkout(TENANT, INVOICE, expires, STRONG)
    assert new != _old_signature(expires)
    for token in (new, _old_signature(expires)):
        assert checkout_link.verify_checkout(TENANT, INVOICE, token, expires, STRONG, now)
        assert not checkout_link.verify_checkout(TENANT, INVOICE, token, expires + 1, STRONG, now)


def test_the_old_signature_ends():
    now = checkout_link.OLD_SIGNATURE_UNTIL
    expires = int((now + timedelta(days=1)).timestamp())
    assert not checkout_link.verify_checkout(TENANT, INVOICE, _old_signature(expires), expires, STRONG, now)
    new = checkout_link.sign_checkout(TENANT, INVOICE, expires, STRONG)
    assert checkout_link.verify_checkout(TENANT, INVOICE, new, expires, STRONG, now)
