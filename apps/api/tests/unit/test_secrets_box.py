"""Gateway secrets are saved encrypted, and the server image holds only what it needs (D36)."""

from __future__ import annotations

import re
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

import pytest
from cryptography.fernet import Fernet
from fastapi import HTTPException

from core.config import Settings
from schemas import TenantSettingsInternalOut, TenantSettingsOut
from services import secrets_box
from services.payment_gateway import own_store_password

API = Path(__file__).resolve().parents[2]
ROOT = API.parents[1]
KEY = Fernet.generate_key().decode()


def _settings(**overrides):
    return Settings(_env_file=None, **overrides)


def _shop(password):
    return TenantSettingsInternalOut(
        tenant_id=uuid4(), theme_id="default", default_language="en", logo_url=None, legal_title_en=None,
        legal_title_bn=None, bin=None, default_vat_rate_pct=Decimal("15"), module_access={},
        created_at=datetime.now(), updated_at=datetime.now(), sslcommerz_store_password=password,
    )


def test_sealed_value_hides_the_secret_and_opens_again():
    sealed = secrets_box.seal("store-pass", KEY)
    assert sealed.startswith("enc1:") and "store-pass" not in sealed
    assert secrets_box.reveal(sealed, KEY) == "store-pass"


def test_old_plain_value_is_read_with_or_without_a_key():
    assert secrets_box.reveal("store-pass", None) == "store-pass"
    assert secrets_box.reveal("store-pass", KEY) == "store-pass"


@pytest.mark.parametrize("key", [None, "", "not-a-fernet-key", Fernet.generate_key().decode()])
def test_missing_or_wrong_key_does_not_open(key):
    with pytest.raises(secrets_box.SecretUnreadable):
        secrets_box.reveal(secrets_box.seal("store-pass", KEY), key)


@pytest.mark.parametrize("key", [None, "  ", "not-a-fernet-key"])
def test_nothing_is_sealed_without_a_usable_key(key):
    with pytest.raises(secrets_box.SecretUnreadable):
        secrets_box.seal("store-pass", key)


def test_a_bad_key_never_stops_the_api():
    _settings(testing=True, secrets_key="not-a-fernet-key").assert_safe_for_runtime()


def test_gateway_gets_the_plain_password():
    settings = _settings(secrets_key=KEY, sslcommerz_store_password="platform-pass")
    assert own_store_password(_shop(secrets_box.seal("shop-pass", KEY)), settings) == "shop-pass"
    assert own_store_password(_shop("old-plain"), settings) == "old-plain"
    assert own_store_password(_shop(None), settings) == "platform-pass"


def test_unreadable_password_switches_the_gateway_off():
    # The platform's own password must not stand in for the shop's.
    settings = _settings(secrets_key=None, sslcommerz_store_password="platform-pass")
    with pytest.raises(HTTPException) as refused:
        own_store_password(_shop(secrets_box.seal("shop-pass", KEY)), settings)
    assert refused.value.status_code == 503
    assert "switched off" in refused.value.detail


def test_settings_answer_has_none_of_the_four_secrets():
    fields = TenantSettingsOut.model_fields
    for column in secrets_box.SECRET_COLUMNS:
        assert column not in fields
        assert f"{column}_set" in fields


def _packages(name):
    lines = (API / name).read_text(encoding="utf-8").splitlines()
    return {re.split(r"[\[<>=!~ ;]", line)[0].lower() for line in lines if re.match(r"[A-Za-z]", line)}


def test_test_packages_are_only_for_development():
    assert not {p for p in _packages("requirements.txt") if p.startswith("pytest")}
    assert not {p for p in _packages("requirements.lock") if p.startswith("pytest")}
    assert {"pytest", "pytest-asyncio"} <= _packages("requirements-dev.txt")


def test_lock_file_pins_and_hashes_every_package():
    lock = (API / "requirements.lock").read_text(encoding="utf-8")
    entries = re.split(r"\n(?=[A-Za-z0-9])", lock)[1:]
    assert entries
    for entry in entries:
        assert "==" in entry.splitlines()[0] and "--hash=sha256:" in entry, entry.splitlines()[0]
    assert _packages("requirements.txt") <= _packages("requirements.lock")


@pytest.mark.parametrize("dockerfile", ["apps/api/Dockerfile", "infra/render/Dockerfile"])
def test_images_install_the_lock_file(dockerfile):
    text = (ROOT / dockerfile).read_text(encoding="utf-8")
    assert "pip install --no-cache-dir --require-hashes -r requirements.lock" in text
    assert "requirements-dev" not in text


# apps/api builds from its own folder, Render from the repository root, which has its own list.
@pytest.mark.parametrize("ignore, patterns", [
    ("apps/api/.dockerignore", ("**/.env*", "tests", "**/__pycache__", "**/.pytest_cache", "**/.ruff_cache")),
    (".dockerignore", ("**/.env*", "apps/api/tests", "**/__pycache__", "**/.pytest_cache", "**/.ruff_cache")),
])
def test_images_leave_out_secrets_tests_and_caches(ignore, patterns):
    path = ROOT / ignore
    lines = {line.strip() for line in path.read_text(encoding="utf-8").splitlines()}
    assert set(patterns) <= lines
