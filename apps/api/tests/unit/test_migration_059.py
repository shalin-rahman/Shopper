"""Static checks for 059_stock_counts.sql. tests/integration/test_stock_counts.py runs it."""

from __future__ import annotations

from pathlib import Path

SQL = (
    Path(__file__).resolve().parents[4] / "database" / "migrations" / "059_stock_counts.sql"
).read_text(encoding="utf-8")

FLAT = " ".join(SQL.split())


def test_is_one_transaction():
    assert SQL.startswith("--")
    assert FLAT.count("BEGIN;") == 1 and FLAT.endswith("COMMIT;")


def test_tables_are_safe_to_run_again_and_isolated():
    for table in ("stock_counts", "stock_count_lines"):
        assert f"CREATE TABLE IF NOT EXISTS tenant_data.{table}" in FLAT
        assert f"ALTER TABLE tenant_data.{table} FORCE ROW LEVEL SECURITY" in FLAT
        assert f"DROP POLICY IF EXISTS tenant_isolation_{table}" in FLAT
        assert f"ON tenant_data.{table} TO shopper_app" in FLAT
    assert "CREATE UNIQUE INDEX IF NOT EXISTS uq_stock_counts_open" in FLAT


def test_links_stay_inside_the_shop():
    assert FLAT.count("DROP CONSTRAINT IF EXISTS") == FLAT.count("ADD CONSTRAINT") == 3
    assert FLAT.count("FOREIGN KEY (tenant_id,") == 3
