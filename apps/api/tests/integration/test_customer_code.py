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
