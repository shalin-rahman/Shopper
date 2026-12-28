"""Static checks on migration 072 (terms a shop agreed to)."""

from pathlib import Path

SQL = (
    Path(__file__).resolve().parents[4] / "database" / "migrations" / "072_terms_accepted.sql"
).read_text(encoding="utf-8")

FLAT = " ".join(SQL.split())


def test_072_is_one_transaction():
    assert SQL.lstrip().startswith("--")
    assert FLAT.count("BEGIN;") == 1 and SQL.rstrip().endswith("COMMIT;")


def test_072_is_safe_to_rerun():
    assert FLAT.count("ADD COLUMN") == FLAT.count("ADD COLUMN IF NOT EXISTS") == 2
    assert FLAT.index("DROP CONSTRAINT IF EXISTS tenant_settings_terms_both") < FLAT.index("ADD CONSTRAINT")


def test_072_does_not_mark_old_shops_as_agreed():
    assert "UPDATE" not in FLAT and "DEFAULT" not in FLAT and "NOT NULL" not in FLAT
