"""Static checks on migration 057 (limits of the till)."""

from pathlib import Path

SQL = (
    Path(__file__).resolve().parents[4] / "database" / "migrations" / "057_till_limits.sql"
).read_text(encoding="utf-8")
FLAT = " ".join(SQL.split())


def test_057_is_one_transaction_and_can_be_rerun():
    assert SQL.lstrip().startswith("--") and SQL.rstrip().endswith("COMMIT;")
    assert FLAT.count("BEGIN;") == 1 and FLAT.count("COMMIT;") == 1
    assert FLAT.count("ADD COLUMN") == FLAT.count("ADD COLUMN IF NOT EXISTS") == 2
    assert "ADD CONSTRAINT" not in FLAT


def test_057_adds_the_limit_and_the_flags():
    assert "cashier_discount_limit_pct NUMERIC(5,2) NOT NULL DEFAULT 5" in FLAT
    assert "CHECK (cashier_discount_limit_pct BETWEEN 0 AND 100)" in FLAT
    assert "tenant_data.invoices ADD COLUMN IF NOT EXISTS review_flags JSONB" in FLAT
