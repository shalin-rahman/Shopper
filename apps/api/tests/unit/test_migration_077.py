"""Static checks on migration 077 (the discount share of an invoice line)."""

from pathlib import Path

SQL = (
    Path(__file__).resolve().parents[4] / "database" / "migrations" / "077_discount_share.sql"
).read_text(encoding="utf-8")

FLAT = " ".join(SQL.split())


def test_077_is_one_transaction():
    assert SQL.lstrip().splitlines()[0].startswith("--")
    assert "BEGIN;" in SQL and SQL.rstrip().endswith("COMMIT;")


def test_077_adds_a_blank_column_and_changes_no_saved_line():
    assert (
        "ALTER TABLE tenant_data.invoice_lines ADD COLUMN IF NOT EXISTS discount_share NUMERIC(15, 2);"
        in FLAT
    )
    assert "UPDATE " not in FLAT and "DEFAULT" not in FLAT
