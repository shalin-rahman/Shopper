"""Static checks on migration 036 (record of deleted shops)."""

from pathlib import Path

MIGRATIONS = Path(__file__).resolve().parents[4] / "database" / "migrations"
SQL = (MIGRATIONS / "036_tenant_deletions.sql").read_text(encoding="utf-8")
FLAT = " ".join(SQL.split())


def test_036_is_one_transaction():
    assert SQL.startswith("--")
    assert "BEGIN;" in SQL and SQL.rstrip().endswith("COMMIT;")
    assert FLAT.count("BEGIN;") == 1 and FLAT.count("COMMIT;") == 1


def test_036_is_safe_to_rerun():
    assert "CREATE TABLE IF NOT EXISTS platform.tenant_deletions (" in FLAT
    assert "CREATE INDEX IF NOT EXISTS idx_tenant_deletions_deleted_at" in FLAT


def test_036_has_no_foreign_key_and_grants_migrate():
    assert "REFERENCES" not in FLAT
    assert "GRANT SELECT, INSERT ON platform.tenant_deletions TO shopper_migrate;" in FLAT
