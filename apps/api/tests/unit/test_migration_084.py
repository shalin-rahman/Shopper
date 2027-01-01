from pathlib import Path

SQL = (Path(__file__).resolve().parents[4] / "database" / "migrations" / "084_invoice_create_request_id.sql").read_text(
    encoding="utf-8")


def test_084_is_one_transaction_and_safe_to_rerun():
    assert "BEGIN;" in SQL and SQL.rstrip().endswith("COMMIT;")
    assert "ADD COLUMN IF NOT EXISTS create_request_id UUID" in SQL
    assert "CREATE UNIQUE INDEX IF NOT EXISTS invoices_create_request_id_key" in SQL
