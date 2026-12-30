import os
from contextlib import asynccontextmanager
from pathlib import Path
from types import SimpleNamespace
from uuid import UUID

import bcrypt
import jwt
import pytest
from fastapi import HTTPException

from conftest import SUPERUSER_PASSWORD as PASSWORD, _make_token
from core.config import Settings, get_settings
from core.superuser import ensure_superuser_staff, is_superuser_login
from routers.auth import LoginBody, login

OWNER_HASH = os.environ["SUPERUSER_PASSWORD_HASH"]
TENANT_ID = UUID("44444444-4444-4444-8444-444444444444")
STAFF_ID = UUID("55555555-5555-4555-8555-555555555555")


def _settings(**kw) -> Settings:
    return Settings(_env_file=None, **kw)


class FakeConn:
    def __init__(self, staff_row=None):
        self.staff_row = staff_row
        self.calls = []

    async def fetchval(self, sql, *args):
        self.calls.append((sql, args))
        return STAFF_ID

    async def fetchrow(self, sql, *args):
        self.calls.append((sql, args))
        return self.staff_row


class FakeCtx:
    tenant_id = TENANT_ID
    dedicated_db = "not-none-so-the-testing-shortcut-is-skipped"
    request = SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace()))  # no pool: nothing is counted

    def __init__(self, conn):
        self.conn = conn

    @asynccontextmanager
    async def transaction(self):
        yield self.conn


def test_credentials_from_the_settings_are_accepted():
    s = _settings()
    assert s.superuser_username == "testowner"
    assert is_superuser_login("testowner", PASSWORD, s)
    assert is_superuser_login(" Testowner ", PASSWORD, s)


@pytest.mark.parametrize(
    "username,password",
    [("testowner", "wrong"), ("someone", PASSWORD), ("testowner", ""), ("", "")],
)
def test_wrong_credentials_are_refused(username, password):
    assert not is_superuser_login(username, password, _settings())


def test_broken_hash_is_refused_not_raised():
    assert not is_superuser_login("testowner", PASSWORD, _settings(superuser_password_hash="not-a-hash"))


def test_without_settings_nobody_is_the_super_user(monkeypatch):
    monkeypatch.setenv("SUPERUSER_USERNAME", "")
    monkeypatch.setenv("SUPERUSER_PASSWORD_HASH", " ")
    s = _settings()
    assert (s.superuser_username, s.superuser_password_hash) == ("", "")
    for name in ("", "testowner"):
        assert not is_superuser_login(name, PASSWORD, s)
    # A right hash without a name is no login either.
    monkeypatch.delenv("SUPERUSER_PASSWORD_HASH")
    assert not is_superuser_login("", PASSWORD, _settings(superuser_password_hash=OWNER_HASH))


async def test_ensure_staff_upserts_active_admin_row():
    conn = FakeConn()
    uid = await ensure_superuser_staff(conn, TENANT_ID, _settings())
    assert uid == STAFF_ID
    sql, args = conn.calls[0]
    assert "ON CONFLICT (tenant_id, username) DO UPDATE" in sql
    assert "role = 'admin'" in sql and "is_active = true" in sql
    assert args[0] == TENANT_ID and args[1] == "testowner"
    assert args[2] == OWNER_HASH


async def test_superuser_login_recreates_staff_and_returns_admin_token():
    conn = FakeConn(staff_row=None)
    result = await login(FakeCtx(conn), LoginBody(username="testowner", password=PASSWORD))
    s = get_settings()
    payload = jwt.decode(result["access_token"], s.jwt_secret_key, algorithms=[s.jwt_algorithm], audience="shopper-api")
    assert payload["role"] == "admin"
    assert payload["su"] is True
    assert payload["uid"] == str(STAFF_ID)
    assert payload["tid"] == str(TENANT_ID)
    assert "INSERT INTO tenant_data.staff" in conn.calls[0][0]


async def test_old_super_user_password_left_in_a_shop_is_refused():
    old = bcrypt.hashpw(b"old-password", bcrypt.gensalt(4)).decode()
    conn = FakeConn(staff_row={"id": STAFF_ID, "username": "testowner", "password_hash": old, "role": "admin"})
    with pytest.raises(HTTPException) as exc:
        await login(FakeCtx(conn), LoginBody(username="testowner", password="old-password"))
    assert exc.value.status_code == 401
    assert conn.calls == []


@pytest.mark.parametrize("name", ["testowner", "TESTOWNER", "Testowner"])
def test_staff_cannot_be_created_with_reserved_name(client, admin_token_headers, name):
    r = client.post(
        "/v1/tenant/staff",
        json={"username": name, "password": "pw-123456", "full_name": "X", "role": "cashier"},
        headers=admin_token_headers,
    )
    assert r.status_code == 400
    assert r.json()["detail"] == "This username is reserved"


@pytest.mark.parametrize("name", ["testowner", " Testowner "])
def test_shop_cannot_register_with_reserved_owner_name(client, name):
    r = client.post(
        "/v1/register",
        json={
            "subdomain": "newshop",
            "company_name_en": "New Shop",
            "company_name_bn": "নতুন দোকান",
            "admin_username": name,
            "admin_password": "pw-123456",
            "terms_version": "2026-12-28",
        },
    )
    assert r.status_code == 400
    assert r.json()["detail"] == "This username is reserved"


def test_similar_names_are_allowed():
    from core.superuser import reject_reserved_username

    for name in ("testowner2", "testowne", "admin"):
        reject_reserved_username(name, _settings())


def _admin_env(monkeypatch):
    monkeypatch.setenv("SHOPPER_ADMIN_API_KEY", "real-key")


def test_platform_login_gives_token_that_opens_admin_routes(client, monkeypatch):
    _admin_env(monkeypatch)
    r = client.post("/v1/admin/login", json={"username": "testowner", "password": PASSWORD})
    assert r.status_code == 200
    token = r.json()["access_token"]
    r = client.get("/v1/admin/tenants", headers={"Authorization": f"Bearer {token}"})
    # Past the auth check: tests have no migrate pool.
    assert r.status_code == 503
    assert r.json()["detail"] == "Migrate database pool not configured"


def test_platform_login_wrong_password_is_401(client, monkeypatch):
    _admin_env(monkeypatch)
    r = client.post("/v1/admin/login", json={"username": "testowner", "password": "nope"})
    assert r.status_code == 401


def test_shop_admin_token_does_not_open_admin_routes(client, monkeypatch):
    _admin_env(monkeypatch)
    r = client.get("/v1/admin/tenants", headers={"Authorization": f"Bearer {_make_token('admin')}"})
    assert r.status_code == 401


def test_admin_key_still_works(client, monkeypatch):
    _admin_env(monkeypatch)
    r = client.get("/v1/admin/tenants", headers={"X-Shopper-Admin-Key": "real-key"})
    assert r.status_code == 503


def test_admin_key_cannot_delete_a_shop(client, monkeypatch):
    _admin_env(monkeypatch)
    r = client.request(
        "DELETE",
        f"/v1/admin/tenants/{TENANT_ID}",
        headers={"X-Shopper-Admin-Key": "real-key"},
        json={"confirm": "demo"},
    )
    assert r.status_code == 403
    assert r.json()["detail"] == "Only the platform owner can delete shops"


def test_platform_token_passes_the_delete_owner_check(client, monkeypatch):
    _admin_env(monkeypatch)
    token = client.post("/v1/admin/login", json={"username": "testowner", "password": PASSWORD}).json()[
        "access_token"
    ]
    r = client.request(
        "DELETE",
        f"/v1/admin/tenants/{TENANT_ID}",
        headers={"Authorization": f"Bearer {token}"},
        json={"confirm": "demo"},
    )
    # Past the owner check: tests have no migrate pool.
    assert r.status_code == 503


def test_platform_token_does_not_open_shop_routes(client, monkeypatch):
    _admin_env(monkeypatch)
    token = client.post("/v1/admin/login", json={"username": "testowner", "password": PASSWORD}).json()[
        "access_token"
    ]
    r = client.get(
        "/v1/tenant/staff",
        headers={"Authorization": f"Bearer {token}", "X-Shopper-Tenant": "demo"},
    )
    assert r.status_code == 403


def _spy(seen):
    async def run(fn, *args, **kwargs):
        seen.append(fn.__name__)
        return fn(*args, **kwargs)

    return run


async def test_shop_login_checks_passwords_off_the_event_loop(monkeypatch):
    import routers.auth as auth_module

    seen = []
    monkeypatch.setattr(auth_module, "run_in_threadpool", _spy(seen))
    conn = FakeConn(staff_row={"password_hash": OWNER_HASH})
    with pytest.raises(HTTPException) as exc:
        await login(FakeCtx(conn), LoginBody(username="someone", password="wrong"))
    assert exc.value.status_code == 401
    assert seen == ["verify"]  # one check, as for the platform admin's name


async def test_platform_admin_name_is_checked_only_against_the_settings(monkeypatch):
    import routers.auth as auth_module

    seen = []
    monkeypatch.setattr(auth_module, "run_in_threadpool", _spy(seen))
    with pytest.raises(HTTPException) as exc:
        await login(FakeCtx(FakeConn()), LoginBody(username=" TestOwner ", password="wrong"))
    assert exc.value.status_code == 401
    assert seen == ["is_superuser_login"]


def test_platform_login_checks_the_password_off_the_event_loop(client, monkeypatch):
    import routers.admin as admin_module

    seen = []
    monkeypatch.setattr(admin_module, "run_in_threadpool", _spy(seen))
    _admin_env(monkeypatch)
    r = client.post("/v1/admin/login", json={"username": "testowner", "password": PASSWORD})
    assert r.status_code == 200
    assert seen == ["is_superuser_login"]


def test_nginx_limits_sign_in_in_both_servers():
    conf = (Path(__file__).resolve().parents[4] / "infra" / "openresty" / "nginx.conf").read_text(
        encoding="utf-8"
    )
    assert "limit_req_zone $binary_remote_addr zone=shopper_login:10m rate=__LOGIN_RATE__r/m;" in conf
    assert "limit_req_status 429;" in conf
    assert conf.count("location ~ ^/api/v1/(admin/login|tenant/auth/(login|password))$ {") == 2
    assert conf.count("limit_req zone=shopper_login burst=5 nodelay;") == 2
