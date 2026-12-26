"""058_shifts.sql: rerunnable, RLS, one open shift per staff member, and the shift of money records."""
from pathlib import Path

SQL = (Path(__file__).resolve().parents[4] / "database" / "migrations" / "058_shifts.sql").read_text(encoding="utf-8")
FLAT = " ".join(SQL.split())


def test_one_transaction_and_rerunnable():
    assert SQL.startswith("--")
    assert SQL.rstrip().endswith("COMMIT;")
    assert SQL.count("BEGIN;") == 1 and SQL.count("COMMIT;") == 1
    assert "CREATE TABLE IF NOT EXISTS tenant_data.shifts" in FLAT
    assert FLAT.count("ADD COLUMN IF NOT EXISTS") == 2
    assert FLAT.count("DROP CONSTRAINT IF EXISTS") == FLAT.count("ADD CONSTRAINT")
    assert "DROP POLICY IF EXISTS" in FLAT and "DROP TRIGGER IF EXISTS" in FLAT


def test_tenant_isolation_and_one_open_shift():
    assert "ALTER TABLE tenant_data.shifts FORCE ROW LEVEL SECURITY" in FLAT
    assert "ON tenant_data.shifts (tenant_id, staff_id) WHERE closed_at IS NULL" in FLAT
    assert "GRANT SELECT, INSERT, UPDATE ON tenant_data.shifts TO shopper_app" in FLAT


def test_money_records_get_a_shift():
    for table in ("invoice_settlements", "invoice_refunds", "expenses", "supplier_payments",
                  "stock_transactions", "account_transfers", "customer_collections"):
        assert f"'{table}'" in FLAT
    assert "NEW.source <> ''pos''" in FLAT
