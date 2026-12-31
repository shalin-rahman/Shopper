"""Plans, payments and trial ends (U15)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import asyncpg

from core.config import clear_settings_cache
from tests.integration.seed import drop_tenant
from tests.integration.test_reports_and_admin import (  # noqa: F401
    ADMIN_API_KEY,
    _client,
    _login,
    _seeded_app,
    live_settings,
    pytestmark,
)

ADMIN = {"X-Shopper-Admin-Key": ADMIN_API_KEY}


async def _sql(dsn: str, sql: str, *args):
    conn = await asyncpg.connect(dsn)
    try:
        return await conn.fetch(sql, *args)
    finally:
        await conn.close()


async def _shop(dsn: str, shop: dict):
    return (await _sql(dsn, "SELECT * FROM platform.tenants WHERE id = $1", shop["tenant_id"]))[0]


def _payment(**extra) -> dict:
    return {
        "amount": "500.00",
        "method": "bkash",
        "reference": "TX1",
        "paid_on": "2026-01-05",
        "months": 1,
        "request_id": str(uuid4()),
        **extra,
    }


async def _run_dunning(client, dry_run: bool = False) -> dict:
    resp = await client.post(f"/v1/admin/cron/dunning?dry_run={str(dry_run).lower()}", headers=ADMIN)
    assert resp.status_code == 200, resp.text
    return resp.json()["processed_actions"]


async def _register(client, dsn: str):
    code = f"trial{uuid4().hex[:8]}"
    resp = await client.post(
        "/v1/register",
        json={
            "subdomain": code,
            "company_name_en": "Trial Shop",
            "company_name_bn": "ট্রায়াল দোকান",
            "admin_username": "owner1",
            "admin_password": "a-long-password-1",
            "terms_version": "2026-12-28",
        },
    )
    assert resp.status_code == 201, resp.text
    return (await _sql(dsn, "SELECT id, status, trial_ends_at FROM platform.tenants WHERE subdomain = $1", code))[0]


async def test_new_shop_trial_end_follows_trial_days(live_settings, monkeypatch):
    async with _seeded_app() as (app, _shops, dsn):
        async with _client(app, None) as client:
            for days in ("", "30"):
                monkeypatch.setenv("TRIAL_DAYS", days)
                clear_settings_cache()
                row = await _register(client, dsn)
                try:
                    assert row["status"] == "trialing"
                    if days:
                        left = row["trial_ends_at"] - datetime.now(timezone.utc)
                        assert timedelta(days=29) < left <= timedelta(days=30)
                    else:
                        assert row["trial_ends_at"] is None
                finally:
                    await drop_tenant(dsn, row["id"])


async def test_shop_without_dates_never_changes_in_a_run(live_settings):
    async with _seeded_app(2) as (app, (active, trial), dsn):
        await _sql(dsn, "UPDATE platform.tenants SET status = 'trialing' WHERE id = $1", trial["tenant_id"])
        async with _client(app, None) as client:
            resp = await client.patch(
                f"/v1/admin/tenants/{active['tenant_id']}/billing",
                json={"plan_name": "Basic", "monthly_fee": "500"},
                headers=ADMIN,
            )
            assert resp.status_code == 200, resp.text
            await _run_dunning(client)
        assert (await _shop(dsn, active))["status"] == "active"
        assert (await _shop(dsn, trial))["status"] == "trialing"


async def test_ended_trial_goes_past_due_then_suspended(live_settings):
    async with _seeded_app() as (app, (shop,), dsn):
        await _sql(dsn, "UPDATE platform.tenants SET status = 'trialing' WHERE id = $1", shop["tenant_id"])
        async with _client(app, None) as client:
            resp = await client.patch(
                f"/v1/admin/tenants/{shop['tenant_id']}/billing",
                json={"plan_name": "Basic", "monthly_fee": "500", "trial_ends_on": "2026-01-01"},
                headers=ADMIN,
            )
            assert resp.status_code == 200, resp.text

            planned = await _run_dunning(client, dry_run=True)
            assert shop["subdomain"] in planned["past_due"]
            assert (await _shop(dsn, shop))["status"] == "trialing"

            assert shop["subdomain"] in (await _run_dunning(client))["past_due"]
            assert shop["subdomain"] not in (await _run_dunning(client))["suspended"]
            await _sql(
                dsn,
                "UPDATE platform.tenants SET last_payment_failed_at = now() - interval '15 days' WHERE id = $1",
                shop["tenant_id"],
            )
            assert shop["subdomain"] in (await _run_dunning(client))["suspended"]
        assert (await _shop(dsn, shop))["status"] == "suspended"


async def test_past_due_by_hand_records_when(live_settings):
    async with _seeded_app() as (app, (shop,), dsn):
        async with _client(app, None) as client:
            resp = await client.patch(
                f"/v1/admin/tenants/{shop['tenant_id']}/status", json={"status": "past_due"}, headers=ADMIN
            )
            assert resp.status_code == 200, resp.text
        assert (await _shop(dsn, shop))["last_payment_failed_at"] is not None


async def test_payment_counts_once_and_a_cancelled_one_moves_the_date_back(live_settings):
    async with _seeded_app() as (app, (shop,), dsn):
        base = f"/v1/admin/tenants/{shop['tenant_id']}"
        async with _client(app, None) as client:
            body = _payment()
            first = await client.post(f"{base}/payments", json=body, headers=ADMIN)
            assert first.status_code == 201, first.text
            again = await client.post(f"{base}/payments", json=body, headers=ADMIN)
            assert again.status_code == 200, again.text
            view = again.json()
            assert len(view["payments"]) == 1
            paid_until = view["subscription"]["paid_until"]
            assert paid_until == first.json()["subscription"]["paid_until"]

            second = await client.post(f"{base}/payments", json=_payment(months=2), headers=ADMIN)
            assert second.status_code == 201, second.text
            assert second.json()["subscription"]["paid_until"] > paid_until
            second_id = second.json()["payments"][0]["id"]

            url = f"{base}/payments/{second_id}/cancel"
            assert (await client.post(url, json={"reason": " "}, headers=ADMIN)).status_code == 422
            cancelled = await client.post(url, json={"reason": "typed twice"}, headers=ADMIN)
            assert cancelled.status_code == 200, cancelled.text
            assert cancelled.json()["subscription"]["paid_until"] == paid_until
            assert cancelled.json()["payments"][0]["cancel_reason"] == "typed twice"
            assert (await client.post(url, json={"reason": "x"}, headers=ADMIN)).status_code == 409

            url = f"{base}/payments/{cancelled.json()['payments'][1]['id']}/cancel"
            last = await client.post(url, json={"reason": "wrong shop"}, headers=ADMIN)
            assert last.json()["subscription"]["paid_until"] is None

        audit = await _sql(
            dsn,
            "SELECT count(*) AS n FROM tenant_data.audit_log WHERE tenant_id = $1"
            " AND table_name = 'platform.billing_transactions'",
            shop["tenant_id"],
        )
        assert audit[0]["n"] == 4


async def test_payment_reopens_past_due_but_suspended_only_when_ticked(live_settings):
    async with _seeded_app(2) as (app, (late, stopped), dsn):
        await _sql(dsn, "UPDATE platform.tenants SET status = 'past_due' WHERE id = $1", late["tenant_id"])
        await _sql(dsn, "UPDATE platform.tenants SET status = 'suspended' WHERE id = $1", stopped["tenant_id"])
        async with _client(app, None) as client:
            url = f"/v1/admin/tenants/{stopped['tenant_id']}/payments"
            assert (await client.post(f"/v1/admin/tenants/{late['tenant_id']}/payments", json=_payment(), headers=ADMIN)).status_code == 201
            assert (await client.post(url, json=_payment(), headers=ADMIN)).status_code == 201
            assert (await _shop(dsn, stopped))["status"] == "suspended"
            assert (await client.post(url, json=_payment(reactivate=True), headers=ADMIN)).status_code == 201
        assert (await _shop(dsn, late))["status"] == "active"
        assert (await _shop(dsn, stopped))["status"] == "active"


async def test_active_shop_past_its_paid_date_goes_past_due(live_settings):
    async with _seeded_app() as (app, (shop,), dsn):
        async with _client(app, None) as client:
            url = f"/v1/admin/tenants/{shop['tenant_id']}/payments"
            assert (await client.post(url, json=_payment(), headers=ADMIN)).status_code == 201
            assert shop["subdomain"] not in (await _run_dunning(client))["past_due"]
            await _sql(
                dsn,
                "UPDATE platform.subscriptions SET expires_at = now() - interval '1 day' WHERE tenant_id = $1",
                shop["tenant_id"],
            )
            assert shop["subdomain"] in (await _run_dunning(client, dry_run=True))["past_due"]
            assert (await _shop(dsn, shop))["status"] == "active"
            assert shop["subdomain"] in (await _run_dunning(client))["past_due"]
        assert (await _shop(dsn, shop))["status"] == "past_due"


async def test_deleting_a_shop_keeps_its_payments(live_settings):
    async with _seeded_app() as (app, (shop,), dsn):
        body = _payment()
        async with _client(app, None) as client:
            url = f"/v1/admin/tenants/{shop['tenant_id']}/payments"
            assert (await client.post(url, json=body, headers=ADMIN)).status_code == 201
        await drop_tenant(dsn, shop["tenant_id"])
        rows = await _sql(
            dsn,
            "SELECT tenant_id, shop_code FROM platform.billing_transactions WHERE request_id = $1::uuid",
            body["request_id"],
        )
        assert [(r["tenant_id"], r["shop_code"]) for r in rows] == [(None, shop["subdomain"])]


async def test_shop_admin_sees_plan_and_days_left(live_settings):
    async with _seeded_app() as (app, (shop,), _dsn):
        async with _client(app, None) as client:
            url = f"/v1/admin/tenants/{shop['tenant_id']}/payments"
            assert (await client.post(url, json=_payment(), headers=ADMIN)).status_code == 201
        async with _client(app, shop["subdomain"]) as client:
            auth = await _login(client, shop["username"], shop["password"])
            resp = await client.get("/v1/tenant/billing", headers=auth)
            assert resp.status_code == 200, resp.text
            data = resp.json()
            assert data["paid_until"] and data["ends_on"] and 27 <= data["days_left"] <= 31


async def test_staff_token_is_refused_on_every_admin_route(live_settings):
    async with _seeded_app() as (app, (shop,), _dsn):
        async with _client(app, shop["subdomain"]) as client:
            auth = await _login(client, shop["username"], shop["password"])
            base = f"/v1/admin/tenants/{shop['tenant_id']}"
            calls = [
                ("GET", f"{base}/billing", None),
                ("PATCH", f"{base}/billing", {"plan_name": "A", "monthly_fee": "1"}),
                ("POST", f"{base}/payments", _payment()),
                ("POST", f"{base}/payments/{uuid4()}/cancel", {"reason": "x"}),
            ]
            for method, url, body in calls:
                resp = await client.request(method, url, json=body, headers=auth)
                assert resp.status_code in (401, 403), (url, resp.status_code)


async def test_cancelling_the_only_payment_gives_back_the_status(live_settings):
    async with _seeded_app() as (app, (shop,), dsn):
        await _sql(dsn, "UPDATE platform.tenants SET status = 'trialing' WHERE id = $1", shop["tenant_id"])
        base = f"/v1/admin/tenants/{shop['tenant_id']}"
        async with _client(app, None) as client:
            paid = await client.post(f"{base}/payments", json=_payment(), headers=ADMIN)
            assert paid.json()["status"] == "active", paid.text
            url = f"{base}/payments/{paid.json()['payments'][0]['id']}/cancel"
            cancelled = await client.post(url, json={"reason": "wrong shop"}, headers=ADMIN)
        assert cancelled.json()["status"] == "trialing", cancelled.text
        assert cancelled.json()["subscription"]["paid_until"] is None


async def test_cancelling_after_a_lapse_gives_back_the_old_date(live_settings):
    async with _seeded_app() as (app, (shop,), dsn):
        base = f"/v1/admin/tenants/{shop['tenant_id']}"
        async with _client(app, None) as client:
            first = await client.post(f"{base}/payments", json=_payment(), headers=ADMIN)
            assert first.status_code == 201, first.text
            # Move the first payment into the past, so the shop has lapsed.
            await _sql(
                dsn,
                "UPDATE platform.billing_transactions SET transaction_date = transaction_date - interval '90 days',"
                " extends_from = extends_from - interval '90 days', extends_to = extends_to - interval '90 days'"
                " WHERE tenant_id = $1",
                shop["tenant_id"],
            )
            await _sql(
                dsn,
                "UPDATE platform.subscriptions SET expires_at = expires_at - interval '90 days' WHERE tenant_id = $1",
                shop["tenant_id"],
            )
            old = (await client.get(f"{base}/billing", headers=ADMIN)).json()["subscription"]["paid_until"]
            second = await client.post(f"{base}/payments", json=_payment(), headers=ADMIN)
            url = f"{base}/payments/{second.json()['payments'][0]['id']}/cancel"
            cancelled = await client.post(url, json={"reason": "typed twice"}, headers=ADMIN)
        assert cancelled.json()["subscription"]["paid_until"] == old, cancelled.text


async def test_a_longer_trial_takes_a_never_paid_shop_out_of_past_due(live_settings):
    async with _seeded_app() as (app, (shop,), dsn):
        await _sql(
            dsn,
            "UPDATE platform.tenants SET status = 'past_due', last_payment_failed_at = now() - interval '15 days',"
            " trial_ends_at = now() - interval '20 days' WHERE id = $1",
            shop["tenant_id"],
        )
        async with _client(app, None) as client:
            resp = await client.patch(
                f"/v1/admin/tenants/{shop['tenant_id']}/billing",
                json={"plan_name": "Basic", "monthly_fee": "500", "trial_ends_on": "2099-01-01"},
                headers=ADMIN,
            )
            assert resp.json()["status"] == "trialing", resp.text
            assert shop["subdomain"] not in (await _run_dunning(client))["suspended"]


async def test_a_reused_request_id_with_other_money_is_refused(live_settings):
    async with _seeded_app() as (app, (shop,), dsn):
        base = f"/v1/admin/tenants/{shop['tenant_id']}"
        body = _payment()
        async with _client(app, None) as client:
            assert (await client.post(f"{base}/payments", json=body, headers=ADMIN)).status_code == 201
            for other in ({"amount": "600.00"}, {"months": 2}):
                again = await client.post(f"{base}/payments", json={**body, **other}, headers=ADMIN)
                assert again.status_code == 409, again.text


async def test_an_admin_status_change_outlives_a_later_cancellation(live_settings):
    async with _seeded_app() as (app, (shop,), dsn):
        await _sql(dsn, "UPDATE platform.tenants SET status = 'trialing' WHERE id = $1", shop["tenant_id"])
        base = f"/v1/admin/tenants/{shop['tenant_id']}"
        async with _client(app, None) as client:

            async def pay_then_cancel(between=None):
                paid = await client.post(f"{base}/payments", json=_payment(), headers=ADMIN)
                assert paid.status_code == 201, paid.text
                if between:
                    await between()
                url = f"{base}/payments/{paid.json()['payments'][0]['id']}/cancel"
                done = await client.post(url, json={"reason": "typed twice"}, headers=ADMIN)
                return done.json()["status"]

            async def stop_and_restart():
                for status in ("suspended", "active"):
                    resp = await client.patch(f"{base}/status", json={"status": status}, headers=ADMIN)
                    assert resp.status_code == 200, resp.text

            assert await pay_then_cancel(stop_and_restart) == "active"
            assert await pay_then_cancel() == "active"


async def test_cancelling_keeps_the_date_of_a_payment_without_dates(live_settings):
    async with _seeded_app() as (app, (shop,), dsn):
        base = f"/v1/admin/tenants/{shop['tenant_id']}"
        async with _client(app, None) as client:
            first = await client.post(f"{base}/payments", json=_payment(), headers=ADMIN)
            assert first.status_code == 201, first.text
            # As a payment recorded before migration 069, by a shop that has since lapsed.
            await _sql(
                dsn,
                "UPDATE platform.billing_transactions SET extends_from = NULL, extends_to = NULL WHERE tenant_id = $1",
                shop["tenant_id"],
            )
            await _sql(
                dsn,
                "UPDATE platform.subscriptions SET expires_at = now() - interval '1 day' WHERE tenant_id = $1",
                shop["tenant_id"],
            )
            second = await client.post(f"{base}/payments", json=_payment(), headers=ADMIN)
            url = f"{base}/payments/{second.json()['payments'][0]['id']}/cancel"
            cancelled = await client.post(url, json={"reason": "typed twice"}, headers=ADMIN)
        assert cancelled.json()["subscription"]["paid_until"] is not None, cancelled.text
