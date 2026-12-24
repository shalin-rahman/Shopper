"""Static checks on migration 046 (request ids on stock changes and returns)."""

from pathlib import Path

import pytest

SQL = (
    Path(__file__).resolve().parents[4] / "database" / "migrations" / "046_stock_request_id.sql"
).read_text(encoding="utf-8")
FLAT = " ".join(SQL.split())


def test_046_is_one_transaction_and_can_be_rerun():
    assert SQL.lstrip().startswith("--") and SQL.rstrip().endswith("COMMIT;")
    assert FLAT.count("BEGIN;") == 1 and FLAT.count("COMMIT;") == 1


@pytest.mark.parametrize("table", ["stock_transactions", "credit_notes"])
def test_046_keeps_one_row_per_shop_and_request(table):
    assert f"ALTER TABLE tenant_data.{table} ADD COLUMN IF NOT EXISTS request_id UUID;" in FLAT
    assert (
        f"CREATE UNIQUE INDEX IF NOT EXISTS uq_{table}_request ON tenant_data.{table}"
        " (tenant_id, request_id) WHERE request_id IS NOT NULL;"
    ) in FLAT
