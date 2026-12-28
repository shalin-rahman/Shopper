"""Static checks on migration 039 (product details and variant group)."""

from pathlib import Path

SQL = (Path(__file__).resolve().parents[4] / "database" / "migrations" / "039_product_variants.sql").read_text(
    encoding="utf-8"
)


def test_039_is_one_transaction_and_rerunnable():
    assert SQL.count("BEGIN;") == 1 and SQL.rstrip().endswith("COMMIT;")
    assert SQL.count("ADD COLUMN") == SQL.count("ADD COLUMN IF NOT EXISTS") == 12
    assert "CREATE INDEX IF NOT EXISTS" in SQL
