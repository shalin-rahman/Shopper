"""The operator's details for the legal pages: from the server's settings, open to everyone, and nothing else."""

import httpx
import pytest

from core.config import Settings
from main import app

FIELDS = ("brand", "name", "address", "email", "phone", "support_hours_en", "support_hours_bn")


async def _get(monkeypatch, **operator):
    monkeypatch.setattr(app.state, "settings", Settings(_env_file=None, platform_root_domain="shop.example", **operator),
                        raising=False)
    # The root domain has no shop, and nobody is signed in.
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="https://shop.example") as client:
        return await client.get("/v1/platform-info")


@pytest.mark.asyncio
async def test_anyone_reads_the_operators_details_and_nothing_else(monkeypatch):
    given = {f"operator_{f}": f" {f} value " for f in FIELDS}
    got = await _get(monkeypatch, **given)
    assert got.status_code == 200
    assert got.json() == {f: f"{f} value" for f in FIELDS}


@pytest.mark.asyncio
async def test_details_that_are_not_set_are_empty(monkeypatch):
    for f in FIELDS:
        monkeypatch.delenv(f"OPERATOR_{f.upper()}", raising=False)
    assert (await _get(monkeypatch)).json() == dict.fromkeys(FIELDS, "")


def test_the_details_come_from_the_environment(monkeypatch):
    monkeypatch.setenv("OPERATOR_NAME", "Test Operator")
    assert Settings(_env_file=None).operator_name == "Test Operator"
