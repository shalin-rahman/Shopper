"""Slow databases and wrong registrations end in a clear answer, never in a hang or a 500."""

from contextlib import asynccontextmanager
from datetime import date
from types import SimpleNamespace

import asyncpg
import openpyxl
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

import core.db as db
from main import app
from routers.registration import RegisterTenantBody
from routers.reports import _vat_register_workbook

BODY = {
    "subdomain": "my-shop",
    "company_name_en": "My Shop",
    "company_name_bn": "আমার দোকান",
    "admin_username": "admin",
    "admin_password": "long-enough",
    "terms_version": "2026-12-28",
}


class _StuckPool:
    def __init__(self, error):
        self.error = error

    @asynccontextmanager
    async def acquire(self):
        raise self.error
        yield


@pytest.mark.parametrize("error", [TimeoutError(), asyncpg.exceptions.LockNotAvailableError("lock timeout")])
def test_a_query_that_times_out_is_a_503(error):
    with TestClient(app, raise_server_exceptions=False) as client:
        app.state.migrate_pool = _StuckPool(error)
        try:
            res = client.post("/v1/register", json=BODY)
        finally:
            app.state.migrate_pool = None
    assert res.status_code == 503
    assert "try again" in res.json()["detail"]


async def test_a_shops_own_pool_has_the_query_limit(monkeypatch):
    seen = {}

    async def create_pool(dsn, **kwargs):
        seen.update(kwargs)
        return object()

    monkeypatch.setattr(db.asyncpg, "create_pool", create_pool)
    monkeypatch.setattr(db, "DEDICATED_POOLS", {})
    monkeypatch.setattr(
        db, "get_settings",
        lambda: SimpleNamespace(
            normalize_dsn=lambda dsn: dsn, database_url="postgresql://u:p@h/main",
            db_pool_size=7, db_query_timeout_seconds=12, db_own_pool_limit=10,
        ),
    )
    await db.get_tenant_pool(None, "shop_db")
    assert (seen["max_size"], seen["command_timeout"]) == (7, 12)


@pytest.mark.parametrize(
    "wrong",
    [
        {"subdomain": "-shop"},
        {"subdomain": "shop-"},
        {"subdomain": "a" * 64},
        {"company_name_en": "   "},
        {"company_name_bn": ""},
        {"admin_username": "ab"},
        {"admin_password": ""},
        {"admin_password": "short"},
        {"terms_version": ""},
        {"terms_version": "yes"},
    ],
)
def test_registration_refuses(wrong):
    with pytest.raises(ValidationError):
        RegisterTenantBody(**{**BODY, **wrong})


def test_registration_needs_consent():
    with pytest.raises(ValidationError):
        RegisterTenantBody(**{k: v for k, v in BODY.items() if k != "terms_version"})


def test_registration_keeps_the_password_as_typed():
    body = RegisterTenantBody(**{**BODY, "company_name_en": " My Shop ", "admin_password": " spaces ok "})
    assert body.company_name_en == "My Shop"
    assert body.admin_password == " spaces ok "


def test_excel_export_never_holds_a_formula():
    row = {
        "invoice_no": "INV-1", "invoice_date": date(2026, 12, 24), "buyer_name_en": '=HYPERLINK("http://x","y")',
        "tin": None, "description_en": "=1+1", "qty": 1, "taxable_value": 100, "vat_amount": 15,
        "discount_amount": 0, "total_amount": 115,
    }
    sheet = openpyxl.load_workbook(_vat_register_workbook([row])).active
    assert sheet["C2"].value == row["buyer_name_en"]
    assert [c.data_type for c in sheet[2]].count("f") == 0
    assert sheet["J2"].value == 115
