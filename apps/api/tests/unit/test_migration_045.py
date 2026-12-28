"""Static checks on migration 045 (product manufacturer)."""

from pathlib import Path

SQL = (
    Path(__file__).resolve().parents[4] / "database" / "migrations" / "045_product_manufacturer.sql"
).read_text(encoding="utf-8")
FLAT = " ".join(SQL.split())


def test_045_is_one_transaction_and_can_be_rerun():
    assert SQL.lstrip().startswith("--") and SQL.rstrip().endswith("COMMIT;")
    assert FLAT.count("BEGIN;") == 1 and FLAT.count("COMMIT;") == 1
    assert "ALTER TABLE tenant_data.products ADD COLUMN IF NOT EXISTS manufacturer TEXT;" in FLAT
