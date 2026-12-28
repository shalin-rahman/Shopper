"""V8: errors of the API, the web app and the till reach the platform admin (D23)."""

from __future__ import annotations

import asyncpg
import pytest

from tests.integration.test_reports_and_admin import (  # noqa: F401
    ADMIN_API_KEY,
    _client,
    _create_product,
    _login,
    _seeded_app,
    live_settings,
    pytestmark,
)

ADMIN = {"X-Shopper-Admin-Key": ADMIN_API_KEY}
ERRORS = "/v1/tenant/errors"

# One value of each kind rule 2 forbids; none may reach the table.
SECRETS = {
    "body": "secret-body-value",
    "token": "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxIn0.c2lnbmF0dXJl",
    "header": "Bearer abc123def456",
    "query": "q=01712345678",
    "name": "Rahima Khatun",
    "phone": "01712345678",
    "amount": "12,500.75",
}
LEAKY = (
    'Failed for "{name}" and \'{body}\' at https://x.example/api/p?{query} '
    "with {header} {token} phone {phone} amount {amount}"
).format(**SECRETS)


def _report(**over) -> dict:
    return {
        "source": "web",
        "app_version": "1.0.0",
        "place": "/invoices",
        "error_type": "TypeError",
        "message": "x is not a function",
        "stack": "at save (main.js:1:200)",
        **over,
    }


async def _rows(dsn: str, place: str) -> list[asyncpg.Record]:
    conn = await asyncpg.connect(dsn)
    try:
        return await conn.fetch("SELECT * FROM platform.error_reports WHERE place = $1", place)
    finally:
        await conn.close()


def _boom_route(app, path: str, error: Exception):
    async def boom():
        raise error

    app.add_api_route(path, boom, methods=["GET"])


def _drop_route(app, path: str):
    app.router.routes[:] = [r for r in app.router.routes if getattr(r, "path", "") != path]


async def _call_boom(app, shop, path: str):
    async with _client(app, shop["subdomain"]) as client:
        # The test client re-raises what a real server would answer with 500.
        with pytest.raises(RuntimeError):
            await client.get(path)


@pytest.mark.asyncio
async def test_an_api_error_is_stored_once_and_counted(live_settings):  # noqa: F811
    async with _seeded_app() as (app, (shop,), dsn):
        path = f"/v1/marketplace/boom-{shop['subdomain']}"
        _boom_route(app, path, RuntimeError(LEAKY))
        try:
            await _call_boom(app, shop, path)
            await _call_boom(app, shop, path)
            (row,) = await _rows(dsn, f"GET {path}")
        finally:
            _drop_route(app, path)
        assert (row["source"], row["error_type"], row["count"]) == ("api", "RuntimeError", 2)
        assert row["tenant_id"] == shop["tenant_id"] and row["trace_id"]
        assert "boom" in row["stack"]
        for secret in SECRETS.values():
            assert secret not in f"{row['message']} {row['stack']}"


@pytest.mark.asyncio
async def test_a_time_limit_503_is_stored(live_settings):  # noqa: F811
    async with _seeded_app() as (app, (shop,), dsn):
        path = f"/v1/marketplace/slow-{shop['subdomain']}"
        _boom_route(app, path, TimeoutError())
        try:
            async with _client(app, shop["subdomain"]) as client:
                assert (await client.get(path)).status_code == 503
            (row,) = await _rows(dsn, f"GET {path}")
        finally:
            _drop_route(app, path)
        assert row["error_type"] == "TimeoutError"


@pytest.mark.asyncio
async def test_a_failing_store_leaves_the_answer_as_it_was(live_settings, monkeypatch):  # noqa: F811
    from services import error_reports

    async def broken(*args, **kwargs):
        raise OSError("disk full")

    monkeypatch.setattr(error_reports, "_save", broken)
    async with _seeded_app() as (app, (shop,), _dsn):
        path = f"/v1/marketplace/slow-{shop['subdomain']}"
        _boom_route(app, path, TimeoutError())
        try:
            async with _client(app, shop["subdomain"]) as client:
                resp = await client.get(path)
        finally:
            _drop_route(app, path)
        assert resp.status_code == 503
        assert resp.json() == {"detail": "The server is busy. Please try again."}


@pytest.mark.asyncio
async def test_an_error_inside_a_rolled_back_sale_is_stored(live_settings, monkeypatch):  # noqa: F811
    import routers.invoices

    async def broken(*args, **kwargs):
        raise RuntimeError("posting failed")

    async with _seeded_app() as (app, (shop,), dsn):
        async with _client(app, shop["subdomain"]) as client:
            auth = await _login(client, shop["username"], shop["password"])
            product = await _create_product(client, auth)
            draft = await client.post(
                "/v1/tenant/invoices",
                json={"invoice_no": "INV-ERR-1", "lines": [
                    {"product_id": product, "description": "Item", "qty": "1", "unit_price": "100.00"}
                ]},
                headers=auth,
            )
            assert draft.status_code == 201, draft.text
            monkeypatch.setattr(routers.invoices, "post_sale", broken)
            with pytest.raises(RuntimeError):
                await client.post(f"/v1/tenant/invoices/{draft.json()['id']}/issue", headers=auth)
            after = await client.get(f"/v1/tenant/invoices/{draft.json()['id']}", headers=auth)
        assert after.json()["status"] == "draft"
        rows = await _rows(dsn, "POST /v1/tenant/invoices/{id}/issue")
        assert [r["tenant_id"] for r in rows] == [shop["tenant_id"]]


@pytest.mark.asyncio
async def test_web_and_till_reports_are_kept_without_private_values(live_settings):  # noqa: F811
    async with _seeded_app() as (app, (shop,), dsn):
        place = f"/screen-{shop['subdomain']}"
        async with _client(app, shop["subdomain"]) as client:
            auth = await _login(client, shop["username"], shop["password"])
            body = _report(
                place=f"{place}?{SECRETS['query']}",
                message=LEAKY,
                stack=f"Error: {LEAKY}\n    at save (https://{shop['subdomain']}.x/main.js?{SECRETS['query']}:1:200)",
                headers={"Authorization": SECRETS["header"]},
                extra_body=SECRETS["body"],
            )
            assert (await client.post(ERRORS, json=body, headers=auth)).status_code == 204
            till = _report(source="mobile", place=place, stack="#0 Cart.add (package:shopper/cart.dart:4:2)\n" * 1000)
            assert (await client.post(ERRORS, json=till, headers=auth)).status_code == 204
            assert (await client.post(ERRORS, json=_report(source="api"), headers=auth)).status_code == 422
            assert (await client.post(ERRORS, json=_report())).status_code == 401
        rows = {r["source"]: r for r in await _rows(dsn, place)}
        assert set(rows) == {"web", "mobile"}
        stored = " ".join(str(v) for v in dict(rows["web"]).values())
        for secret in SECRETS.values():
            assert secret not in stored
        assert shop["subdomain"] + ".x" not in rows["web"]["stack"]
        assert "main.js" in rows["web"]["stack"] and ":1:200" in rows["web"]["stack"]
        assert len(rows["mobile"]["stack"].encode()) <= 8192


@pytest.mark.asyncio
async def test_the_admin_list_done_reopen_and_cleanup(live_settings):  # noqa: F811
    async with _seeded_app() as (app, (shop,), dsn):
        place = f"/admin-{shop['subdomain']}"
        async with _client(app, shop["subdomain"]) as client:
            auth = await _login(client, shop["username"], shop["password"])
            await client.post(ERRORS, json=_report(place=place), headers=auth)
            cashier = {"username": f"c{shop['subdomain']}", "password": "cashier-pass-123", "role": "cashier"}
            assert (await client.post("/v1/tenant/staff", json=cashier, headers=auth)).status_code == 201
            till = await _login(client, cashier["username"], cashier["password"])

        async with _client(app, None) as admin:
            assert (await admin.get("/v1/admin/errors", headers=till)).status_code in (401, 403)

            async def mine() -> dict:
                resp = await admin.get("/v1/admin/errors", headers=ADMIN)
                assert resp.status_code == 200, resp.text
                return next(r for r in resp.json()["items"] if r["place"] == place)

            row = await mine()
            assert row["shop"] == shop["subdomain"] and row["done_at"] is None
            url = f"/v1/admin/errors/{row['id']}/done"
            assert (await admin.post(url, headers=till)).status_code in (401, 403)
            assert (await admin.post(url, headers=ADMIN)).status_code == 204
            assert (await mine())["done_at"] is not None

            async with _client(app, shop["subdomain"]) as client:
                await client.post(ERRORS, json=_report(place=place), headers=auth)
            again = await mine()
            assert again["done_at"] is None and again["count"] == 2

        conn = await asyncpg.connect(dsn)
        try:
            await conn.execute(
                "UPDATE platform.error_reports SET last_seen = now() - interval '91 days' WHERE place = $1", place
            )
        finally:
            await conn.close()
        async with _client(app, shop["subdomain"]) as client:
            await client.post(ERRORS, json=_report(place=f"{place}-new"), headers=auth)
        assert await _rows(dsn, place) == []


@pytest.mark.asyncio
async def test_deleting_a_shop_deletes_its_error_rows(live_settings):  # noqa: F811
    from services.tenant_delete import delete_tenant_rows

    async with _seeded_app() as (app, (shop,), dsn):
        place = f"/gone-{shop['subdomain']}"
        async with _client(app, shop["subdomain"]) as client:
            auth = await _login(client, shop["username"], shop["password"])
            assert (await client.post(ERRORS, json=_report(place=place), headers=auth)).status_code == 204
        conn = await asyncpg.connect(dsn)
        try:
            async with conn.transaction():
                await delete_tenant_rows(conn, shop["tenant_id"])
        finally:
            await conn.close()
        assert await _rows(dsn, place) == []
