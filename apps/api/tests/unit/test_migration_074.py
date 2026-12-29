"""Static checks on migration 074 (how long a sent sale stays on the phone)."""

from pathlib import Path

SQL = (
    Path(__file__).resolve().parents[4] / "database" / "migrations" / "074_phone_sale_days.sql"
).read_text(encoding="utf-8")

FLAT = " ".join(SQL.split())


def test_074_is_one_transaction():
    assert SQL.lstrip().startswith("--")
    assert FLAT.count("BEGIN;") == 1 and SQL.rstrip().endswith("COMMIT;")


def test_074_is_safe_to_rerun():
    assert FLAT.count("ADD COLUMN") == FLAT.count("ADD COLUMN IF NOT EXISTS") == 1
    assert FLAT.index("DROP CONSTRAINT IF EXISTS tenant_settings_phone_sale_days") < FLAT.index("ADD CONSTRAINT")


def test_074_starts_every_shop_at_30_days():
    assert "phone_sale_days INTEGER NOT NULL DEFAULT 30" in FLAT


def test_074_allows_only_the_four_choices():
    assert "CHECK (phone_sale_days IN (0, 30, 90, 365))" in FLAT
