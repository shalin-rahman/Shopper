"""Static checks on migration 068 (error reports)."""

from pathlib import Path

SQL = (
    Path(__file__).resolve().parents[4] / "database" / "migrations" / "068_error_reports.sql"
).read_text(encoding="utf-8")

FLAT = " ".join(SQL.split())


def test_068_is_one_transaction():
    assert SQL.lstrip().startswith("--")
    assert FLAT.count("BEGIN;") == 1 and SQL.rstrip().endswith("COMMIT;")


def test_068_is_safe_to_rerun():
    assert "CREATE TABLE IF NOT EXISTS platform.error_reports" in FLAT
    assert "UNIQUE (source, place, error_type)" in FLAT


def test_068_lets_the_api_use_the_table_and_ties_rows_to_the_shop():
    assert "GRANT SELECT, INSERT, UPDATE, DELETE ON platform.error_reports TO shopper_app;" in FLAT
    assert "REFERENCES platform.tenants (id) ON DELETE CASCADE" in FLAT
