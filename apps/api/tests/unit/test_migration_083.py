"""Static checks on migration 083 (the status a billing payment changed)."""

from pathlib import Path

SQL = (
    Path(__file__).resolve().parents[4] / "database" / "migrations" / "083_payment_previous_status.sql"
).read_text(encoding="utf-8")


def test_083_is_one_transaction_and_safe_to_rerun():
    assert "BEGIN;" in SQL and SQL.rstrip().endswith("COMMIT;")
    assert "ADD COLUMN IF NOT EXISTS previous_status TEXT" in SQL
