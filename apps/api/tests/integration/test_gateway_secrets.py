"""Gateway secrets on the scratch database: saved encrypted, never sent back, old plain ones encrypted once (D36)."""

from __future__ import annotations

import os
from uuid import UUID

import pytest
from cryptography.fernet import Fernet

from core.config import get_settings
from scripts import encrypt_secrets
from services import secrets_box
from tests.integration.test_pos_e2e import live_settings  # noqa: F401
from tests.integration.test_sale_integrity import shop  # noqa: F401

pytestmark = pytest.mark.skipif(
    not (
        os.getenv("INTEGRATION_TEST") == "1"
        and os.getenv("MIGRATE_DATABASE_URL")
        and os.getenv("DATABASE_URL")
    ),
    reason="Set INTEGRATION_TEST=1, MIGRATE_DATABASE_URL and DATABASE_URL to run the secret checks",
)

SECRETS = {
    "sslcommerz_store_password": "store-pass",
    "bkash_app_secret": "app-secret",
    "bkash_password": "bkash-pass",
    "nagad_private_key": "private-key",
}


@pytest.fixture
def key(monkeypatch):
    value = Fernet.generate_key().decode()
    monkeypatch.setenv("SECRETS_KEY", value)
    get_settings.cache_clear()
    yield value
    get_settings.cache_clear()


def _without_key(monkeypatch):
    monkeypatch.setenv("SECRETS_KEY", "")
    get_settings.cache_clear()


async def _stored(db, tenant_id):
    row = await db.fetchrow(
        f"SELECT sslcommerz_store_id, {', '.join(SECRETS)} FROM platform.tenant_settings WHERE tenant_id = $1",
        tenant_id,
    )
    return dict(row)


async def test_saved_secrets_are_encrypted_and_never_sent_back(shop, key):  # noqa: F811
    client, db, tenant_id = shop
    saved = await client.patch(
        "/v1/tenant/settings", json={"sslcommerz_store_id": "test-store", **SECRETS}
    )
    assert saved.status_code == 200, saved.text
    stored = await _stored(db, tenant_id)
    assert stored.pop("sslcommerz_store_id") == "test-store"
    for column, plain in SECRETS.items():
        assert stored[column].startswith("enc1:") and plain not in stored[column]
        assert secrets_box.reveal(stored[column], key) == plain

    for answer in (saved, await client.get("/v1/tenant/settings")):
        body = answer.json()
        assert body["sslcommerz_store_id"] == "test-store"
        for column, plain in SECRETS.items():
            assert column not in body and body[f"{column}_set"] is True
            assert plain not in answer.text
        assert "enc1:" not in answer.text


async def test_clearing_needs_no_key_and_saving_does(shop, key, monkeypatch):  # noqa: F811
    client, db, tenant_id = shop
    assert (await client.patch("/v1/tenant/settings", json=SECRETS)).status_code == 200
    _without_key(monkeypatch)

    refused = await client.patch("/v1/tenant/settings", json={"bkash_password": "new-pass"})
    assert refused.status_code == 503 and "SECRETS_KEY" in refused.json()["detail"]
    assert secrets_box.reveal((await _stored(db, tenant_id))["bkash_password"], key) == "bkash-pass"

    cleared = await client.patch("/v1/tenant/settings", json={"bkash_password": ""})
    assert cleared.status_code == 200, cleared.text
    assert cleared.json()["bkash_password_set"] is False
    assert cleared.json()["nagad_private_key_set"] is True
    assert (await _stored(db, tenant_id))["bkash_password"] is None


async def test_only_the_admin_saves_gateway_settings(shop, key):  # noqa: F811
    client, db, _ = shop
    assert (await client.patch("/v1/tenant/settings", json={"sslcommerz_store_id": "test-store"})).status_code == 200
    made = await client.post(
        "/v1/tenant/staff", json={"username": "boss", "password": "manager-pass-1", "role": "manager"}
    )
    assert made.status_code == 201, made.text
    login = await client.post("/v1/tenant/auth/login", json={"username": "boss", "password": "manager-pass-1"})
    client.headers["Authorization"] = f"Bearer {login.json()['access_token']}"
    for body in ({"sslcommerz_store_id": "x"}, {"sslcommerz_store_password": "x"}):
        assert (await client.patch("/v1/tenant/settings", json=body)).status_code == 403
    for answer in (
        await client.get("/v1/tenant/settings"),
        await client.patch("/v1/tenant/settings", json={"phone": "01700000000"}),
    ):
        assert answer.status_code == 200 and answer.json()["sslcommerz_store_id"] is None


async def test_script_encrypts_old_plain_values_once(shop, key, capsys):  # noqa: F811
    _, db, tenant_id = shop
    await db.execute(
        "UPDATE platform.tenant_settings SET sslcommerz_store_password = 'old-plain', bkash_password = '' "
        "WHERE tenant_id = $1", tenant_id,
    )
    subdomain = await db.fetchval("SELECT subdomain FROM platform.tenants WHERE id = $1", UUID(str(tenant_id)))

    assert await encrypt_secrets.run(subdomain) == 0
    first = await _stored(db, tenant_id)
    assert secrets_box.reveal(first["sslcommerz_store_password"], key) == "old-plain"
    assert first["bkash_password"] == ""

    assert await encrypt_secrets.run(subdomain) == 0
    assert await _stored(db, tenant_id) == first
    out = capsys.readouterr()
    assert "old-plain" not in out.out + out.err


async def test_script_refuses_without_a_key_or_with_another_one(shop, key, monkeypatch, capsys):  # noqa: F811
    _, db, tenant_id = shop
    subdomain = await db.fetchval("SELECT subdomain FROM platform.tenants WHERE id = $1", UUID(str(tenant_id)))
    other = secrets_box.seal("kept", Fernet.generate_key().decode())
    await db.execute(
        "UPDATE platform.tenant_settings SET sslcommerz_store_password = $1, bkash_password = 'plain' "
        "WHERE tenant_id = $2", other, tenant_id,
    )
    assert await encrypt_secrets.run(subdomain) == 1
    assert (await _stored(db, tenant_id))["bkash_password"] == "plain"

    _without_key(monkeypatch)
    assert await encrypt_secrets.run(subdomain) == 2
    assert (await _stored(db, tenant_id))["bkash_password"] == "plain"
    assert "SECRETS_KEY" in capsys.readouterr().err
