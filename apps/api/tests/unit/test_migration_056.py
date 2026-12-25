"""Static checks on migration 056 (more details of customers and suppliers)."""

from pathlib import Path

SQL = (
    Path(__file__).resolve().parents[4] / "database" / "migrations" / "056_party_details.sql"
).read_text(encoding="utf-8")
FLAT = " ".join(SQL.split())


def test_056_is_one_transaction_and_can_be_rerun():
    assert SQL.lstrip().startswith("--") and SQL.rstrip().endswith("COMMIT;")
    assert FLAT.count("BEGIN;") == 1 and FLAT.count("COMMIT;") == 1
    assert FLAT.count("ADD COLUMN") == FLAT.count("ADD COLUMN IF NOT EXISTS") == 12
    # Checks come with their column, so a rerun does not add them twice.
    assert "ADD CONSTRAINT" not in FLAT


def test_056_gives_old_rows_a_type_and_no_custom_fields():
    assert "customer_type TEXT NOT NULL DEFAULT 'retail' CHECK (customer_type IN ('retail', 'wholesale'))" in FLAT
    assert FLAT.count("attributes JSONB NOT NULL DEFAULT '{}'::jsonb") == 2
