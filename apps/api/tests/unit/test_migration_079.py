"""Static checks on migration 079 (the mark on the platform owner's staff row)."""

from pathlib import Path

SQL = (
    Path(__file__).resolve().parents[4] / "database" / "migrations" / "079_owner_staff.sql"
).read_text(encoding="utf-8")

FLAT = " ".join(SQL.split())


def test_079_is_one_transaction():
    assert SQL.lstrip().splitlines()[0].startswith("--")
    assert "BEGIN;" in SQL and SQL.rstrip().endswith("COMMIT;")


def test_079_adds_the_mark_and_can_run_again():
    assert "ADD COLUMN IF NOT EXISTS is_platform_owner BOOLEAN NOT NULL DEFAULT false" in FLAT


def test_079_leaves_a_row_a_staff_member_made():
    assert "full_name = 'Platform Super User'" in FLAT
    assert "NOT EXISTS" in FLAT and "a.changed_by <> 'system'" in FLAT
