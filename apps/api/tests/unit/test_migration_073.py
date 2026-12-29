"""Static checks on migration 073 (how old a till's product list may get before it says so)."""

from pathlib import Path

SQL = (
    Path(__file__).resolve().parents[4] / "database" / "migrations" / "073_catalog_age.sql"
).read_text(encoding="utf-8")

FLAT = " ".join(SQL.split())


def test_073_is_one_transaction():
    assert SQL.lstrip().startswith("--")
    assert FLAT.count("BEGIN;") == 1 and SQL.rstrip().endswith("COMMIT;")


def test_073_is_safe_to_rerun():
    assert FLAT.count("ADD COLUMN") == FLAT.count("ADD COLUMN IF NOT EXISTS") == 2
    assert FLAT.index("DROP CONSTRAINT IF EXISTS tenant_settings_catalog_hours") < FLAT.index("ADD CONSTRAINT")


def test_073_starts_every_shop_at_one_hour_and_one_day():
    assert "catalog_note_hours SMALLINT NOT NULL DEFAULT 1" in FLAT
    assert "catalog_warn_hours SMALLINT NOT NULL DEFAULT 24" in FLAT


def test_073_keeps_the_note_before_the_warning():
    assert "CHECK (catalog_note_hours >= 1 AND catalog_note_hours < catalog_warn_hours" in FLAT
    assert "catalog_warn_hours <= 720)" in FLAT
