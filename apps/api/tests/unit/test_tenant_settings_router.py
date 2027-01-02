"""GET and PATCH /v1/tenant/settings work on the caller's own row in platform.tenant_settings."""

import json
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from uuid import UUID

import pytest
from fastapi import HTTPException

from core.tax_numbers import HIGH_VALUE
from routers.settings import get_tenant_settings, update_tenant_settings
from schemas import TenantSettingsOut, TenantSettingsUpdate

TENANT = UUID(int=9)
ADMIN = {"role": "admin"}


class Settings:
    testing = False


class Conn:
    def __init__(self, row):
        self.row = row
        self.calls = []

    async def fetchrow(self, sql, *args):
        self.calls.append((" ".join(sql.split()), args))
        return self.row


class Tx:
    def __init__(self, conn):
        self.conn = conn

    async def __aenter__(self):
        return self.conn

    async def __aexit__(self, *exc):
        return False


class Ctx:
    tenant_id = TENANT
    dedicated_db = None

    def __init__(self, conn, subdomain="demo"):
        self.conn = conn
        self.subdomain = subdomain

    def transaction(self):
        return Tx(self.conn)


def _row():
    now = datetime.now(timezone.utc)
    return {
        "tenant_id": TENANT, "theme_id": "default", "default_language": "bn", "logo_url": None,
        "legal_title_en": "Shop", "legal_title_bn": "Shop", "bin": None,
        "default_vat_rate_pct": 7.5, "module_access": {"pos": True},
        "created_at": now, "updated_at": now,
    }


@pytest.mark.asyncio
async def test_returns_the_row_for_the_callers_tenant():
    conn = Conn(_row())

    out = await get_tenant_settings(Ctx(conn), ADMIN, Settings())

    ((sql, args),) = conn.calls
    assert "FROM platform.tenant_settings WHERE tenant_id = $1" in sql
    assert args == (TENANT,)
    assert out.default_language == "bn"
    assert out.default_vat_rate_pct == Decimal("7.5")


@pytest.mark.asyncio
async def test_missing_row_is_404():
    with pytest.raises(HTTPException) as exc:
        await get_tenant_settings(Ctx(Conn(None)), ADMIN, Settings())

    assert exc.value.status_code == 404


@pytest.mark.asyncio
async def test_no_subdomain_is_400_and_reads_nothing():
    conn = Conn(_row())

    with pytest.raises(HTTPException) as exc:
        await get_tenant_settings(Ctx(conn, subdomain=None), ADMIN, Settings())

    assert exc.value.status_code == 400
    assert conn.calls == []


@pytest.mark.asyncio
async def test_module_access_read_as_text_is_parsed():
    # Without a JSONB codec asyncpg hands back the column as a string.
    conn = Conn({**_row(), "module_access": '{"pos": false}'})

    out = await get_tenant_settings(Ctx(conn), ADMIN, Settings())

    assert out.module_access == {"pos": False}


@pytest.mark.asyncio
async def test_patch_sets_only_the_sent_fields_for_the_callers_tenant():
    conn = Conn({**_row(), "default_language": "en", "module_access": '{"pos": false}'})

    out = await update_tenant_settings(
        Ctx(conn), TenantSettingsUpdate(default_language="en", module_access={"pos": False}), ADMIN, Settings()
    )

    ((sql, args),) = conn.calls
    assert sql.startswith("UPDATE platform.tenant_settings SET default_language = $1, module_access = $2::jsonb WHERE tenant_id = $3")
    assert args == ("en", json.dumps({"pos": False}), TENANT)
    assert out.default_language == "en"
    assert out.module_access == {"pos": False}


@pytest.mark.asyncio
async def test_patch_can_clear_an_optional_field():
    conn = Conn(_row())

    await update_tenant_settings(Ctx(conn), TenantSettingsUpdate(logo_url=None), ADMIN, Settings())

    ((sql, args),) = conn.calls
    assert "SET logo_url = $1 WHERE" in sql
    assert args == (None, TENANT)


@pytest.mark.parametrize("field", ["theme_id", "default_language", "default_vat_rate_pct", "module_access"])
@pytest.mark.asyncio
async def test_patch_null_on_a_required_field_is_422(field):
    conn = Conn(_row())

    with pytest.raises(HTTPException) as exc:
        await update_tenant_settings(Ctx(conn), TenantSettingsUpdate(**{field: None}), ADMIN, Settings())

    assert exc.value.status_code == 422
    assert field in exc.value.detail
    assert conn.calls == []


@pytest.mark.asyncio
async def test_patch_with_no_row_is_404():
    with pytest.raises(HTTPException) as exc:
        await update_tenant_settings(Ctx(Conn(None)), TenantSettingsUpdate(theme_id="dark"), ADMIN, Settings())

    assert exc.value.status_code == 404


@pytest.mark.asyncio
async def test_patch_with_empty_body_returns_current_settings():
    conn = Conn(_row())

    out = await update_tenant_settings(Ctx(conn), TenantSettingsUpdate(), ADMIN, Settings())

    ((sql, _),) = conn.calls
    assert sql.startswith("SELECT")
    assert out.theme_id == "default"


@pytest.mark.parametrize("body", [{"default_language": "fr"}, {"default_vat_rate_pct": "101"}, {"theme_id": ""}])
def test_patch_schema_rejects_bad_values(body):
    with pytest.raises(ValueError):
        TenantSettingsUpdate(**body)


@pytest.mark.asyncio
@pytest.mark.parametrize("field", ["catalog_note_hours", "catalog_warn_hours"])
async def test_only_the_admin_changes_when_the_product_list_is_old(field):
    conn = Conn(_row())
    body = TenantSettingsUpdate(**{field: 12})

    with pytest.raises(HTTPException) as exc:
        await update_tenant_settings(Ctx(conn), body, {"role": "manager"}, Settings())
    assert exc.value.status_code == 403
    assert conn.calls == []

    await update_tenant_settings(Ctx(conn), body, {"role": "admin"}, Settings())
    assert field in conn.calls[0][0]


@pytest.mark.asyncio
@pytest.mark.parametrize("days", [0, 30, 90, 365])
async def test_a_manager_sets_how_long_sales_stay_on_the_phone(days):
    conn = Conn(_row())

    await update_tenant_settings(Ctx(conn), TenantSettingsUpdate(phone_sale_days=days), {"role": "manager"}, Settings())

    ((sql, args),) = conn.calls
    assert "phone_sale_days = $1" in sql
    assert args == (days, TENANT)


def test_the_buyer_number_limit_can_be_read_but_not_set():
    assert TenantSettingsOut.model_fields["buyer_number_from"].default == HIGH_VALUE
    assert "buyer_number_from" not in TenantSettingsUpdate.model_fields


@pytest.mark.parametrize("days", [7, 1, -30, 366])
def test_other_days_for_the_phone_are_refused(days):
    with pytest.raises(ValueError):
        TenantSettingsUpdate(phone_sale_days=days)


@pytest.mark.asyncio
async def test_the_days_for_the_phone_cannot_be_emptied():
    with pytest.raises(HTTPException) as exc:
        await update_tenant_settings(
            Ctx(Conn(_row())), TenantSettingsUpdate(phone_sale_days=None), {"role": "admin"}, Settings()
        )
    assert exc.value.status_code == 422


@pytest.mark.asyncio
async def test_only_the_admin_changes_vat_registration():
    conn = Conn(_row())
    body = TenantSettingsUpdate(vat_registered=True)

    with pytest.raises(HTTPException) as exc:
        await update_tenant_settings(Ctx(conn), body, {"role": "manager"}, Settings())
    assert exc.value.status_code == 403
    assert conn.calls == []

    await update_tenant_settings(Ctx(conn), body, {"role": "admin"}, Settings())
    ((sql, args),) = conn.calls
    assert "vat_registered = $1" in sql
    assert args == (True, TENANT)


@pytest.mark.asyncio
async def test_only_the_admin_sets_the_bangla_qr_and_it_is_checked():
    good = json.loads(Path(__file__).with_name("bangla_qr.json").read_text(encoding="utf-8"))["good"][0]["text"]
    conn = Conn(_row())
    for role, text, status in (("manager", good, 403), ("admin", good[:-4] + "0000", 422)):
        with pytest.raises(HTTPException) as exc:
            await update_tenant_settings(Ctx(conn), TenantSettingsUpdate(bangla_qr=text), {"role": role}, Settings())
        assert exc.value.status_code == status
    assert conn.calls == []

    for text, saved in ((f" {good}\n", good), (" ", None), (None, None)):
        await update_tenant_settings(Ctx(conn), TenantSettingsUpdate(bangla_qr=text), {"role": "admin"}, Settings())
        assert conn.calls.pop()[1] == (saved, TENANT)


@pytest.mark.parametrize("days", [1, 7, 365])
@pytest.mark.asyncio
async def test_a_manager_sets_how_long_a_quotation_is_valid(days):
    conn = Conn(_row())

    await update_tenant_settings(Ctx(conn), TenantSettingsUpdate(quotation_days=days), {"role": "manager"}, Settings())

    ((sql, args),) = conn.calls
    assert "quotation_days = $1" in sql
    assert args == (days, TENANT)


@pytest.mark.parametrize("days", [0, -1, 366])
def test_other_days_for_a_quotation_are_refused(days):
    with pytest.raises(ValueError):
        TenantSettingsUpdate(quotation_days=days)
