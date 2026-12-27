"""Static checks on migration 065 (delivery details on invoices)."""

from pathlib import Path

SQL = (
    Path(__file__).resolve().parents[4] / "database" / "migrations" / "065_invoice_delivery.sql"
).read_text(encoding="utf-8")

FLAT = " ".join(SQL.split())


def test_065_is_one_transaction():
    assert SQL.lstrip().splitlines()[0].startswith("--")
    assert "BEGIN;" in SQL and SQL.rstrip().endswith("COMMIT;")


def test_065_is_safe_to_rerun():
    assert FLAT.count("ADD COLUMN") == FLAT.count("ADD COLUMN IF NOT EXISTS") == 5
    assert FLAT.count("DROP CONSTRAINT IF EXISTS") == FLAT.count("ADD CONSTRAINT") == 1


def test_065_salesperson_is_of_the_same_shop():
    assert "FOREIGN KEY (tenant_id, salesperson_id) REFERENCES tenant_data.staff (tenant_id, id)" in FLAT
