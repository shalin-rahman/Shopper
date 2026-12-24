"""Settings the Render container works out before it starts the API."""

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[4]
_spec = importlib.util.spec_from_file_location("render_start", ROOT / "infra" / "render" / "start.py")
start = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(start)

NEON = (
    "postgresql://neondb_owner:p%40ss@ep-cool-sun-123456-pooler.ap-southeast-1.aws.neon.tech"
    "/neondb?sslmode=require&channel_binding=require"
)
ENV = {
    "OWNER_DATABASE_URL": NEON, "SHOPPER_APP_PASSWORD": "a+/b=", "SHOPPER_MIGRATE_PASSWORD": "m",
    "SUPERUSER_USERNAME": "owner", "SUPERUSER_PASSWORD_HASH": "hash",
}


def test_neon_url_becomes_direct_and_keeps_tls():
    assert start.direct_url(NEON) == (
        "postgresql://neondb_owner:p%40ss@ep-cool-sun-123456.ap-southeast-1.aws.neon.tech/neondb?sslmode=require"
    )


def test_api_gets_the_limited_roles_and_never_the_owner():
    env = start.api_env(ENV)
    assert env["DATABASE_URL"].startswith("postgresql://shopper_app:a%2B%2Fb%3D@ep-cool-sun-123456.")
    assert env["MIGRATE_DATABASE_URL"].startswith("postgresql://shopper_migrate:m@")
    assert "neondb_owner" not in "".join(env.values())
    assert env["ALLOW_TENANT_OVERRIDE"] == "false"


def test_root_domain_defaults_to_the_render_host():
    env = start.api_env({**ENV, "RENDER_EXTERNAL_HOSTNAME": "my-shop.onrender.com"})
    assert env["PLATFORM_ROOT_DOMAIN"] == "onrender.com"
    assert env["STOREFRONT_PUBLIC_BASE_URL"] == "https://onrender.com"
    env = start.api_env({**ENV, "PLATFORM_ROOT_DOMAIN": "shop.example"})
    assert env["STOREFRONT_PUBLIC_BASE_URL"] == "https://shop.example"


@pytest.mark.parametrize("missing", list(ENV))
def test_a_missing_setting_stops_the_start(missing):
    with pytest.raises(SystemExit, match=missing):
        start.api_env({**ENV, missing: ""})


def test_the_api_role_cannot_be_the_owner():
    with pytest.raises(SystemExit, match="owner"):
        start.api_env({**ENV, "OWNER_DATABASE_URL": NEON.replace("neondb_owner", "shopper_app")})
