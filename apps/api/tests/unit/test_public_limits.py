from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from main import app
from routers.storefront import like_pattern

BODY = {
    "subdomain": "www",
    "company_name_en": "Test",
    "company_name_bn": "টেস্ট",
    "admin_username": "owner",
    "admin_password": "nodi-pare-bari-9",
    "terms_version": "2026-12-01",
}


@pytest.mark.parametrize("name", ["www", "api", "admin", "app", "mail", "static", "shop", "support", "shopper"])
def test_a_reserved_name_is_refused(name):
    with TestClient(app) as client:
        res = client.post("/v1/register", json={**BODY, "subdomain": name})
    assert res.status_code == 400
    assert res.json()["detail"] == "This name is reserved"


def test_search_text_is_literal():
    assert like_pattern("50%_a\\b") == "%50\\%\\_a\\\\b%"
    assert like_pattern("") is None and like_pattern(None) is None


@pytest.mark.parametrize("path", ["/v1/marketplace/search", "/v1/storefront/products"])
def test_search_text_is_at_most_100_characters(path):
    with TestClient(app, base_url="http://demo.localhost") as client:
        assert client.get(path, params={"q": "a" * 101}).status_code == 422


def test_certificate_script_reads_settings_before_workers_start():
    # nginx workers have no environment: os.getenv inside check() would return nil.
    lua = (Path(__file__).resolve().parents[4] / "infra" / "openresty" / "lua" / "allow_domain.lua").read_text(
        encoding="utf-8"
    )
    assert lua.index("os.getenv") < lua.index("function _M.check")
    assert "os.getenv" not in lua[lua.index("function _M.check"):]
    assert "certificate-allowed" in lua
