"""Static checks on migration 051 (one opening entry for each shop from before the ledger)."""

from pathlib import Path

import pytest

SQL = (
    Path(__file__).resolve().parents[4] / "database" / "migrations" / "051_opening_balances.sql"
).read_text(encoding="utf-8")
FLAT = " ".join(SQL.split())


def test_051_is_one_transaction_and_can_be_rerun():
    assert SQL.lstrip().startswith("--") and SQL.rstrip().endswith("COMMIT;")
    assert FLAT.count("BEGIN;") == 1 and FLAT.count("COMMIT;") == 1
    assert "ADD COLUMN IF NOT EXISTS opening_as_of DATE" in FLAT
    assert "WHERE o.reference_type = 'opening'" in FLAT


def test_051_stops_for_a_role_that_cannot_see_every_shop():
    assert FLAT.index("SET LOCAL row_security = off;") < FLAT.index("INSERT INTO")


@pytest.mark.parametrize("code", ["1100", "1200", "2100", "2300"])
def test_051_opens_the_account(code):
    assert f"tenant_id, '{code}'" in FLAT


def test_051_uses_the_bangladesh_date():
    assert "(now() AT TIME ZONE 'Asia/Dhaka')::date" in FLAT and "CURRENT_DATE" not in FLAT


def test_051_recomputes_the_balances_last():
    assert FLAT.index("UPDATE tenant_data.accounts") > FLAT.rindex("INSERT INTO tenant_data.ledger_entries")
