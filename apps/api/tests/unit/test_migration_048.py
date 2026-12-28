"""Static checks on migration 048 (request ids on expenses, supplier payments, supplier returns and transfers)."""

from pathlib import Path

import pytest

SQL = (
    Path(__file__).resolve().parents[4] / "database" / "migrations" / "048_money_request_id.sql"
).read_text(encoding="utf-8")
FLAT = " ".join(SQL.split())


def test_048_is_one_transaction_and_can_be_rerun():
    assert SQL.lstrip().startswith("--") and SQL.rstrip().endswith("COMMIT;")
    assert FLAT.count("BEGIN;") == 1 and FLAT.count("COMMIT;") == 1


@pytest.mark.parametrize("table", ["expenses", "supplier_payments", "debit_notes", "account_transfers"])
def test_048_keeps_one_row_per_shop_and_request(table):
    assert f"ALTER TABLE tenant_data.{table} ADD COLUMN IF NOT EXISTS request_id UUID;" in FLAT
    assert (
        f"CREATE UNIQUE INDEX IF NOT EXISTS uq_{table}_request ON tenant_data.{table}"
        " (tenant_id, request_id) WHERE request_id IS NOT NULL;"
    ) in FLAT
