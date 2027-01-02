from pathlib import Path

SQL = (Path(__file__).resolve().parents[4] / "database" / "migrations" / "087_line_warranty.sql").read_text(
    encoding="utf-8")


def test_087_is_one_transaction_and_safe_to_rerun():
    assert SQL.count("BEGIN;") == 1 and SQL.rstrip().endswith("COMMIT;")
    assert "ALTER TABLE tenant_data.invoice_lines ADD COLUMN IF NOT EXISTS warranty_months INT;" in SQL
    assert "ALTER TABLE tenant_data.invoices ADD COLUMN IF NOT EXISTS issued_at TIMESTAMPTZ;" in SQL
