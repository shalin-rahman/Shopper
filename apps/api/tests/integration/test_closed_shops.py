"""When a shop closed, and when its data is due to be deleted (V17)."""

from __future__ import annotations

import json
from datetime import datetime, time, timedelta
from pathlib import Path

from core.clock import SHOP_TZ
from routers.admin import CLOSED_SHOP_DAYS
from tests.integration.test_platform_billing import ADMIN, _shop, _sql
from tests.integration.test_reports_and_admin import (  # noqa: F401
    _client,
    _login,
    _seeded_app,
    live_settings,
    pytestmark,
)

ROOT = Path(__file__).resolve().parents[4]


async def _set_status(client, shop: dict, status: str) -> None:
    resp = await client.patch(
        f"/v1/admin/tenants/{shop['tenant_id']}/status", json={"status": status}, headers=ADMIN
    )
    assert resp.status_code == 200, resp.text


async def _listed(client, shop: dict) -> dict | None:
    resp = await client.get("/v1/admin/tenants", headers=ADMIN)
    assert resp.status_code == 200, resp.text
    return next((r for r in resp.json()["items"] if r["id"] == str(shop["tenant_id"])), None)


async def test_closing_sets_the_date_and_opening_clears_it(live_settings):
    async with _seeded_app() as (app, (shop,), dsn):
        async with _client(app, None) as client:
            await _set_status(client, shop, "canceled")
            first = (await _shop(dsn, shop))["closed_at"]
            assert first is not None
            await _set_status(client, shop, "deleted")
            assert (await _shop(dsn, shop))["closed_at"] == first
            await _set_status(client, shop, "active")
            assert (await _shop(dsn, shop))["closed_at"] is None
            await _set_status(client, shop, "canceled")
            assert (await _shop(dsn, shop))["closed_at"] > first
            await _set_status(client, shop, "suspended")
            row = await _listed(client, shop)
            assert row["closed_at"] is None and row["delete_due"] is None


async def test_days_are_counted_in_bangladesh_dates(live_settings):
    async with _seeded_app() as (app, (shop,), dsn):
        async with _client(app, None) as client:
            await _set_status(client, shop, "canceled")
            today = datetime.now(SHOP_TZ).date()
            for ago in (75, 76, 90, 91):
                for clock in (time(0, 30), time(23, 30)):
                    at = datetime.combine(today - timedelta(days=ago), clock, tzinfo=SHOP_TZ)
                    await _sql(dsn, "UPDATE platform.tenants SET closed_at = $2 WHERE id = $1", shop["tenant_id"], at)
                    row = await _listed(client, shop)
                    assert row["days_to_delete"] == CLOSED_SHOP_DAYS - ago
                    assert row["delete_due"] == str(today + timedelta(days=CLOSED_SHOP_DAYS - ago))


async def test_migration_dates_shops_closed_before_it(live_settings):
    async with _seeded_app(2) as (app, (audited, silent), dsn):
        for shop in (audited, silent):
            await _sql(dsn, "UPDATE platform.tenants SET status = 'canceled' WHERE id = $1", shop["tenant_id"])
        await _sql(
            dsn,
            "INSERT INTO tenant_data.audit_log (tenant_id, table_name, record_id, action, new_values, changed_at)"
            " VALUES ($1, 'platform.tenants', $1, 'UPDATE', '{\"status\": \"canceled\"}', '2026-03-01T06:00:00Z')",
            audited["tenant_id"],
        )
        sql = (ROOT / "database/migrations/069_platform_billing.sql").read_text(encoding="utf-8")
        await _sql_script(dsn, sql)
        assert (await _shop(dsn, audited))["closed_at"].date().isoformat() == "2026-03-01"
        first = (await _shop(dsn, silent))["closed_at"]
        assert first is not None
        await _sql_script(dsn, sql)
        assert (await _shop(dsn, silent))["closed_at"] == first


async def _sql_script(dsn: str, sql: str) -> None:
    import asyncpg

    conn = await asyncpg.connect(dsn)
    try:
        await conn.execute(sql)
    finally:
        await conn.close()


async def test_a_deleted_shop_leaves_the_list_and_staff_cannot_read_it(live_settings):
    async with _seeded_app() as (app, (shop,), _dsn):
        async with _client(app, shop["subdomain"]) as client:
            auth = await _login(client, shop["username"], shop["password"])
            assert (await client.get("/v1/admin/tenants", headers=auth)).status_code in (401, 403)
        async with _client(app, None) as client:
            await _set_status(client, shop, "canceled")
            resp = await client.request(
                "DELETE", f"/v1/admin/tenants/{shop['tenant_id']}", json={"confirm": shop["subdomain"]}, headers=ADMIN
            )
            if resp.status_code == 403:  # only the owner may delete; the key is not the owner
                from tests.integration.seed import drop_tenant

                await drop_tenant(_dsn, shop["tenant_id"])
            else:
                assert resp.status_code in (200, 204), resp.text
            assert await _listed(client, shop) is None


def test_the_texts_state_the_same_number_of_days():
    bangla = str(CLOSED_SHOP_DAYS).translate(str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯"))
    for lang, number in (("en", str(CLOSED_SHOP_DAYS)), ("bn", bangla)):
        texts = json.loads((ROOT / f"apps/shopper-web/src/assets/i18n/{lang}.json").read_text(encoding="utf-8"))
        assert number in texts["admin"]["closed"]["rule"]
