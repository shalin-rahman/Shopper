"""Static checks on migration 071 (sign-in tries)."""

from pathlib import Path

SQL = (
    Path(__file__).resolve().parents[4] / "database" / "migrations" / "071_login_attempts.sql"
).read_text(encoding="utf-8")

FLAT = " ".join(SQL.split())


def test_071_is_one_transaction():
    assert SQL.lstrip().startswith("--")
    assert FLAT.count("BEGIN;") == 1 and SQL.rstrip().endswith("COMMIT;")


def test_071_is_safe_to_rerun():
    assert "CREATE TABLE IF NOT EXISTS platform.login_attempts" in FLAT
    assert FLAT.count("CREATE INDEX") == FLAT.count("CREATE INDEX IF NOT EXISTS")


def test_071_lets_the_api_use_the_table_and_ties_rows_to_the_shop():
    assert "GRANT SELECT, INSERT, UPDATE, DELETE ON platform.login_attempts TO shopper_app;" in FLAT
    assert "REFERENCES platform.tenants (id) ON DELETE CASCADE" in FLAT
