"""A customer code left out is given by the server (V38)."""

from __future__ import annotations

import asyncio
import os

import pytest

from tests.integration.test_reports_and_admin import _client, _login, _seeded_app, live_settings  # noqa: F401

pytestmark = pytest.mark.skipif(
    not (
        os.getenv("INTEGRATION_TEST") == "1"
        and os.getenv("MIGRATE_DATABASE_URL")
        and os.getenv("DATABASE_URL")
    ),
    reason="Set INTEGRATION_TEST=1, MIGRATE_DATABASE_URL and DATABASE_URL to run customer code tests",
)

CUSTOMERS = "/v1/tenant/customers"


@pytest.mark.asyncio
async def test_a_code_left_out_is_the_next_c_number(live_settings):  # noqa: F811
    async with _seeded_app() as (app, shops, _dsn):
        async with _client(app, shops[0]["subdomain"]) as client:
            client.headers.update(await _login(client, shops[0]["username"], shops[0]["password"]))

            async def make(**body):
                return await client.post(CUSTOMERS, json={"name_en": "Karim", **body})

            # A till code and a code with letters do not count.
            for code in ("C9", "T500", "CX999"):
                assert (await make(code=code)).status_code == 201
            first = await make()
            assert (first.status_code, first.json()["code"]) == (201, "C10"), first.text

            both = await asyncio.gather(make(), make())
            assert [r.status_code for r in both] == [201, 201], [r.text for r in both]
            assert sorted(r.json()["code"] for r in both) == ["C11", "C12"]

            assert (await make(code="C12")).status_code == 409
            assert (await make(code="")).status_code == 422


@pytest.mark.asyncio
async def test_blank_and_very_long_codes(live_settings):  # noqa: F811
    async with _seeded_app() as (app, shops, _dsn):
        async with _client(app, shops[0]["subdomain"]) as client:
            client.headers.update(await _login(client, shops[0]["username"], shops[0]["password"]))

            blank = await client.post(CUSTOMERS, json={"name_en": "A", "code": "   "})
            assert blank.status_code == 422, blank.text
            long = await client.post(CUSTOMERS, json={"name_en": "B", "code": "C" + "9" * 31})
            assert long.status_code == 201, long.text
            for _ in range(2):
                made = await client.post(CUSTOMERS, json={"name_en": "C"})
                assert made.status_code == 201 and len(made.json()["code"]) <= 11, made.text


@pytest.mark.asyncio
async def test_a_typed_ten_digit_code_is_stepped_over(live_settings):  # noqa: F811
    async with _seeded_app() as (app, shops, _dsn):
        async with _client(app, shops[0]["subdomain"]) as client:
            client.headers.update(await _login(client, shops[0]["username"], shops[0]["password"]))

            for code in ("C999999999", "C1000000000"):
                assert (await client.post(CUSTOMERS, json={"name_en": "A", "code": code})).status_code == 201
            made = await client.post(CUSTOMERS, json={"name_en": "B"})
            assert (made.status_code, made.json().get("code")) == (201, "C1000000001"), made.text
