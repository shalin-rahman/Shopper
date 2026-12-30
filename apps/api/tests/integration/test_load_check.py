"""The load check's own run ends without errors at 10 users."""

from __future__ import annotations

from scripts import load_check
from tests.integration.test_pos_e2e import live_settings  # noqa: F401
from tests.integration.test_sale_integrity import _product, pytestmark, shop  # noqa: F401


async def test_ten_users_without_errors(shop):  # noqa: F811
    client, _, _ = shop
    await _product(client)
    results = await load_check.run(client, "admin", "password-e2e", users=10, rounds=2)
    assert {name: row["errors"][:1] for name, row in results.items() if row["errors"]} == {}
    assert results["sale: issue"]["count"] == 20
    assert set(results) == {
        "sign-in", "full sync", "product search", "sale: draft", "sale: issue", "sync", "day end",
    }
