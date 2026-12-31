from pathlib import Path

import bcrypt
import pytest
from fastapi import HTTPException

from core.config import DEFAULT_DEV_JWT_SECRET, PUBLISHED_SUPERUSER_PASSWORD, Settings
from routers.admin import _require_admin, _tenant_row

STRONG = "x" * 32


def _settings(**overrides):
    return Settings(_env_file=None, **overrides)


def test_default_jwt_secret_rejected_outside_testing():
    with pytest.raises(RuntimeError, match="JWT_SECRET_KEY"):
        _settings(testing=False, jwt_secret_key=DEFAULT_DEV_JWT_SECRET).assert_safe_for_runtime()


def test_empty_jwt_secret_rejected():
    with pytest.raises(RuntimeError, match="JWT_SECRET_KEY"):
        _settings(testing=False, jwt_secret_key="").assert_safe_for_runtime()


def test_short_jwt_secret_rejected():
    with pytest.raises(RuntimeError, match="32"):
        _settings(testing=False, jwt_secret_key="x" * 31).assert_safe_for_runtime()


def test_strong_secret_accepted():
    _settings(testing=False, jwt_secret_key=STRONG).assert_safe_for_runtime()


@pytest.mark.parametrize("field", ["superuser_username", "superuser_password_hash"])
def test_missing_super_user_rejected(field):
    with pytest.raises(RuntimeError, match="SUPERUSER_USERNAME and SUPERUSER_PASSWORD_HASH"):
        _settings(testing=False, jwt_secret_key=STRONG, **{field: " "}).assert_safe_for_runtime()


def test_damaged_super_user_hash_rejected():
    # What Docker Compose leaves of an unquoted hash.
    with pytest.raises(RuntimeError, match="single quotes"):
        _settings(testing=False, jwt_secret_key=STRONG, superuser_password_hash="$2b$12.def").assert_safe_for_runtime()


def test_published_super_user_password_rejected_under_any_hash():
    fresh = bcrypt.hashpw(PUBLISHED_SUPERUSER_PASSWORD.encode(), bcrypt.gensalt(4)).decode()
    with pytest.raises(RuntimeError, match="published"):
        _settings(testing=False, jwt_secret_key=STRONG, superuser_password_hash=fresh).assert_safe_for_runtime()


def test_storefront_address_follows_the_root_domain():
    assert _settings(platform_root_domain="shop.example").storefront_public_base_url == "https://shop.example"
    own = _settings(platform_root_domain="shop.example", storefront_public_base_url="https://other.example")
    assert own.storefront_public_base_url == "https://other.example"


def test_admin_list_shows_the_configured_address():
    row = _tenant_row({"subdomain": "acme", "status": "active"}, _settings(platform_root_domain="shop.example"))
    assert row == {"subdomain": "acme", "status": "active", "storefront_url": "https://acme.shop.example"}


def test_compose_passes_the_super_user_and_runs_no_redis():
    compose = (Path(__file__).resolve().parents[4] / "docker-compose.yml").read_text(encoding="utf-8")
    assert "SUPERUSER_USERNAME: ${SUPERUSER_USERNAME:-}" in compose
    assert "SUPERUSER_PASSWORD_HASH: ${SUPERUSER_PASSWORD_HASH:-}" in compose
    assert "REDIS_URL: ${REDIS_URL:-}" in compose
    assert "redis:" not in compose


def test_no_redis_is_deployed_or_assumed(monkeypatch):
    root = Path(__file__).resolve().parents[4]
    assert "redis" not in (root / "render.yaml").read_text(encoding="utf-8").lower()
    monkeypatch.delenv("REDIS_URL", raising=False)
    assert _settings().redis_url is None


@pytest.mark.parametrize("gateway", ["infra/openresty/nginx.conf", "infra/render/nginx.conf"])
def test_gateway_error_log_keeps_signatures_out(gateway):
    conf = (Path(__file__).resolve().parents[4] / gateway).read_text(encoding="utf-8")
    assert "limit_req_log_level info;" in conf
    assert "location ~ ^/api/.*(checkout|/payments/ipn/)" in conf
    assert "error_log /dev/stderr crit;" in conf
    assert "strict-origin-when-cross-origin" not in conf


def test_schema_isolation_mode_refused():
    # It never set app.tenant_id, so row security hid every shop's rows.
    with pytest.raises(ValueError, match="tenant_isolation_mode"):
        _settings(tenant_isolation_mode="schema")


def test_testing_mode_allows_default():
    _settings(testing=True, jwt_secret_key=DEFAULT_DEV_JWT_SECRET).assert_safe_for_runtime()


def test_require_admin_rejects_wrong_key():
    with pytest.raises(HTTPException) as exc:
        _require_admin("wrong", _settings(shopper_admin_api_key="right-key"))
    assert exc.value.status_code == 401


def test_require_admin_rejects_missing_key():
    with pytest.raises(HTTPException) as exc:
        _require_admin(None, _settings(shopper_admin_api_key="right-key"))
    assert exc.value.status_code == 401


def test_require_admin_accepts_right_key():
    _require_admin("right-key", _settings(shopper_admin_api_key="right-key"))


LIMITS = [
    ("staff_session_hours", 12, 1, 24),
    ("db_pool_size", 10, 2, 50),
    ("db_query_timeout_seconds", 30, 5, 90),
    ("payment_hold_minutes", 30, 15, 120),
]


@pytest.mark.parametrize("name, default, low, high", LIMITS)
def test_a_server_limit_has_a_default_and_a_range(monkeypatch, name, default, low, high):
    monkeypatch.delenv(name.upper(), raising=False)
    assert getattr(_settings(), name) == default
    # Compose passes an unset setting as an empty string.
    assert getattr(_settings(**{name: " "}), name) == default
    assert getattr(_settings(**{name: str(low)}), name) == low
    assert getattr(_settings(**{name: str(high)}), name) == high
    for wrong in (low - 1, high + 1, "many"):
        with pytest.raises(ValueError, match=name):
            _settings(**{name: wrong})


def test_every_setting_is_in_compose_the_example_and_the_deploy_notes():
    import re

    root = Path(__file__).resolve().parents[4]
    compose, example, deploy = (
        (root / p).read_text(encoding="utf-8") for p in ("docker-compose.yml", ".env.example", "docs/DEPLOY.md")
    )
    internal = {"testing", "integration_test", "jwt_algorithm", "tenant_isolation_mode"}
    names = [n.upper() for n in Settings.model_fields if n not in internal]
    # The two request rates are the gateway's, not the API's.
    for name in names + ["API_RATE_PER_SECOND", "LOGIN_RATE_PER_MINUTE"]:
        assert re.search(rf"^\s+{name}: ", compose, re.M), f"{name} is not in docker-compose.yml"
        assert re.search(rf"^(# )?{name}=", example, re.M), f"{name} is not in .env.example"
        assert re.search(rf"\b{name}\b", deploy), f"{name} is not in docs/DEPLOY.md"
