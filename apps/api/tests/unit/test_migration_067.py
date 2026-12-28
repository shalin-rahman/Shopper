"""Static checks on migration 067 (sales before or after returns)."""

from pathlib import Path

SQL = (
    Path(__file__).resolve().parents[4] / "database" / "migrations" / "067_sales_after_returns.sql"
).read_text(encoding="utf-8")

FLAT = " ".join(SQL.split())


def test_067_is_one_transaction():
    assert SQL.lstrip().startswith("--")
    assert FLAT.count("BEGIN;") == 1 and SQL.rstrip().endswith("COMMIT;")


def test_067_is_safe_to_rerun_and_keeps_the_old_figures():
    assert FLAT.count("ADD COLUMN") == FLAT.count("ADD COLUMN IF NOT EXISTS") == 1
    assert "sales_after_returns BOOLEAN NOT NULL DEFAULT false" in FLAT
