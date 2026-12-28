"""Static checks on migration 050 (how expenses, supplier payments and deliveries are paid)."""

from pathlib import Path

import pytest

SQL = (
    Path(__file__).resolve().parents[4] / "database" / "migrations" / "050_money_methods.sql"
).read_text(encoding="utf-8")
FLAT = " ".join(SQL.split())


def test_050_is_one_transaction_and_can_be_rerun():
    assert SQL.lstrip().startswith("--") and SQL.rstrip().endswith("COMMIT;")
    assert FLAT.count("BEGIN;") == 1 and FLAT.count("COMMIT;") == 1
    assert FLAT.count("ADD COLUMN") == FLAT.count("ADD COLUMN IF NOT EXISTS")


@pytest.mark.parametrize("table, column", [
    ("expenses", "payment_method TEXT NOT NULL DEFAULT 'cash'"),
    ("supplier_payments", "is_advance BOOLEAN NOT NULL DEFAULT false"),
    ("stock_transactions", "paid_by TEXT"),
])
def test_050_adds_the_column(table, column):
    assert f"ALTER TABLE tenant_data.{table} ADD COLUMN IF NOT EXISTS {column};" in FLAT
