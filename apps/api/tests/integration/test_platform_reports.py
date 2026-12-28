"""The platform owner's reports: shops, billing, activity, changes (U16)."""

from __future__ import annotations

import io
import json
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from uuid import uuid4

import asyncpg
import openpyxl

from core.clock import SHOP_TZ
from tests.integration.test_reports_and_admin import (  # noqa: F401
    ADMIN_API_KEY,
    _client,
    _login,
    _seeded_app,
    live_settings,
    pytestmark,
)

ADMIN = {"X-Shopper-Admin-Key": ADMIN_API_KEY}
REPORTS = ("shops", "billing", "activity", "changes")
AMOUNT = "98765.43"


async def _sql(dsn: str, sql: str, *args):
    conn = await asyncpg.connect(dsn)
    try:
        return await conn.fetch(sql, *args)
    finally:
        await conn.close()


async def _get(client, name: str) -> dict:
    resp = await client.get(f"/v1/admin/reports/{name}", headers=ADMIN)
    assert resp.status_code == 200, resp.text
    return resp.json()


async def _sale(dsn: str, shop: dict, **extra):
    await _sql(
        dsn,
        "INSERT INTO tenant_data.invoices (tenant_id, invoice_no, total_amount, amount_paid, status, created_at) "
        "VALUES ($1, $2, $3::text::numeric, $3::text::numeric, $4, $5)",
        shop["tenant_id"], f"PR-{uuid4().hex[:8]}", AMOUNT,
        extra.get("status", "paid"), extra.get("at", datetime.now(SHOP_TZ)),
    )


def _month(report: dict) -> dict:
    month = datetime.now(SHOP_TZ).strftime("%Y-%m")
    empty = {"new": 0, "suspended": 0, "deleted": 0}
    return next((m for m in report["months"] if m["month"] == month), empty)


def _row(report: dict, shop: dict) -> dict:
    return next(s for s in report["shops"] if s["code"] == shop["subdomain"])


async def test_counts_by_status_and_month(live_settings):
    async with _seeded_app(3) as (app, (a, b, c), dsn):
        async with _client(app, None) as client:
            before = await _get(client, "shops")
            resp = await client.patch(
                f"/v1/admin/tenants/{a['tenant_id']}/status", json={"status": "suspended"}, headers=ADMIN
            )
            assert resp.status_code == 200, resp.text
            await _sql(dsn, "UPDATE platform.tenants SET status = 'trialing' WHERE id = $1", b["tenant_id"])
            gone = f"gone{uuid4().hex[:8]}"
            await _sql(
                dsn,
                "INSERT INTO platform.tenant_deletions (tenant_id, subdomain, status, deleted_by) "
                "VALUES ($1, $2, 'deleted', 'platform-admin')",
                uuid4(), gone,
            )
            try:
                after = await _get(client, "shops")
                for status, change in (("active", -2), ("suspended", 1), ("trialing", 1)):
                    assert after["statuses"].get(status, 0) - before["statuses"].get(status, 0) == change, status
                assert _month(after)["suspended"] - _month(before)["suspended"] == 1
                assert _month(after)["deleted"] - _month(before)["deleted"] == 1
                assert _month(after)["new"] == _month(before)["new"] >= 3

                changes = (await _get(client, "changes"))["changes"]
                mine = next(r for r in changes if r["code"] == a["subdomain"])
                assert (mine["from_status"], mine["to_status"], mine["by"]) == ("active", "suspended", "platform-admin")
                assert next(r for r in changes if r["code"] == gone)["to_status"] == "deleted"
            finally:
                await _sql(dsn, "DELETE FROM platform.tenant_deletions WHERE subdomain = $1", gone)


async def test_billing_income_fees_trials_and_past_due(live_settings):
    async with _seeded_app(3) as (app, (a, b, c), dsn):
        async with _client(app, None) as client:
            before = await _get(client, "billing")
            plan = f"plan{uuid4().hex[:6]}"
            await _sql(
                dsn,
                "INSERT INTO platform.subscriptions (tenant_id, plan_name, monthly_fee) VALUES ($1, $2, 750)",
                a["tenant_id"], plan,
            )
            for cancelled in (False, True):
                await _sql(
                    dsn,
                    "INSERT INTO platform.billing_transactions (tenant_id, shop_code, amount, paid_on, cancelled_at) "
                    "VALUES ($1, $2, 500, '2026-01-05', CASE WHEN $3 THEN now() END)",
                    a["tenant_id"], a["subdomain"], cancelled,
                )
            await _sql(
                dsn,
                "UPDATE platform.tenants SET status = 'trialing', trial_ends_at = now() + interval '3 days' "
                "WHERE id = $1",
                b["tenant_id"],
            )
            failed = datetime.now(SHOP_TZ) - timedelta(days=5)
            await _sql(
                dsn,
                "UPDATE platform.tenants SET status = 'past_due', last_payment_failed_at = $2 WHERE id = $1",
                c["tenant_id"], failed,
            )

            after = await _get(client, "billing")
            assert [r for r in after["income"] if r["plan"] == plan] == [
                {"month": "2026-01", "plan": plan, "amount": "500.00"}
            ]
            assert float(after["expected_monthly"]) - float(before["expected_monthly"]) == 750
            assert b["subdomain"] in [r["code"] for r in after["trials_ending"]]
            late = next(r for r in after["past_due"] if r["code"] == c["subdomain"])
            assert late["days_overdue"] == 5
            assert late["suspends_on"] == (failed.date() + timedelta(days=14)).isoformat()


async def test_activity_reads_own_database_and_survives_one_that_is_down(live_settings, monkeypatch):
    import routers.platform_reports as platform_reports

    async with _seeded_app(3) as (app, (a, own, down), dsn):
        await _sale(dsn, a)
        await _sale(dsn, a, at=datetime.now(SHOP_TZ) - timedelta(days=40))
        await _sale(dsn, a, status="cancelled")
        await _sale(dsn, own)
        for shop, name in ((own, "own_db_test"), (down, "no_such_db_test")):
            await _sql(
                dsn, "UPDATE platform.tenants SET dedicated_database_name = $2 WHERE id = $1",
                shop["tenant_id"], name,
            )
        real = platform_reports.admin_connection
        read = []

        @asynccontextmanager
        async def connect(db_name):
            read.append(db_name)
            if db_name != "own_db_test":
                async with real(db_name) as conn:
                    yield conn
                return
            conn = await asyncpg.connect(dsn)
            try:
                yield conn
            finally:
                await conn.close()

        monkeypatch.setattr(platform_reports, "admin_connection", connect)
        async with _client(app, None) as client:
            report = await _get(client, "activity")

        shared = _row(report, a)
        assert (shared["database"], shared["available"]) == ("shared", True)
        assert shared["invoices_30d"] == 1
        assert shared["last_sale"] == datetime.now(SHOP_TZ).date().isoformat()
        assert (shared["active_staff"], shared["branches"], shared["products"]) == (1, 1, 0)
        assert "own_db_test" in read
        assert (_row(report, own)["database"], _row(report, own)["invoices_30d"]) == ("own", 1)
        lost = _row(report, down)
        assert lost["available"] is False
        assert [lost[k] for k in ("last_sale", "invoices_30d", "active_staff", "branches", "products")] == [None] * 5


async def test_no_shop_amounts_files_and_access(live_settings):
    async with _seeded_app() as (app, (a,), dsn):
        await _sale(dsn, a)
        async with _client(app, a["subdomain"]) as client:
            token = await _login(client, a["username"], a["password"])
        async with _client(app, None) as client:
            for name in REPORTS:
                path = f"/v1/admin/reports/{name}"
                assert AMOUNT.split(".")[0] not in json.dumps(await _get(client, name))
                assert (await client.get(path)).status_code == 401
                assert (await client.get(path, headers=token)).status_code in (401, 403)
                for lang in ("en", "bn"):
                    resp = await client.get(f"{path}?format=xlsx&lang={lang}", headers=ADMIN)
                    assert resp.status_code == 200, resp.text
                    book = openpyxl.load_workbook(io.BytesIO(resp.content))
                    cells = [str(c.value) for sheet in book for row in sheet.iter_rows() for c in row]
                    assert not any(AMOUNT.split(".")[0] in cell for cell in cells)
                    assert "Shopper" in cells
