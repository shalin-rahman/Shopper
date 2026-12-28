"""Static checks on migration 042 (ending older staff sessions)."""

from pathlib import Path

SQL = (
    Path(__file__).resolve().parents[4] / "database" / "migrations" / "042_staff_sessions.sql"
).read_text(encoding="utf-8")
FLAT = " ".join(SQL.split())


def test_042_is_one_transaction():
    assert SQL.lstrip().splitlines()[0].startswith("--")
    assert SQL.rstrip().endswith("COMMIT;")
    assert FLAT.count("BEGIN;") == 1 and FLAT.count("COMMIT;") == 1


def test_042_adds_the_column_and_can_be_rerun():
    assert "ALTER TABLE tenant_data.staff ADD COLUMN IF NOT EXISTS sessions_valid_from TIMESTAMPTZ;" in FLAT
