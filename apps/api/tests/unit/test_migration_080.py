"""Static checks on migration 080 (prices that include VAT)."""

from pathlib import Path

SQL = (
    Path(__file__).resolve().parents[4] / "database" / "migrations" / "080_prices_include_vat.sql"
).read_text(encoding="utf-8")

FLAT = " ".join(SQL.split())


def test_080_is_one_transaction():
    assert "BEGIN;" in SQL and SQL.rstrip().endswith("COMMIT;")


def test_080_adds_both_columns_off_and_can_run_again():
    column = "ADD COLUMN IF NOT EXISTS prices_include_vat BOOLEAN NOT NULL DEFAULT false"
    assert f"ALTER TABLE platform.tenant_settings {column};" in FLAT
    assert f"ALTER TABLE tenant_data.invoices {column};" in FLAT
