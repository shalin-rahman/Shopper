"""Static checks on migration 037 (Operating Expenses 5001 & collection AR 1100)."""

from pathlib import Path

SQL = (
    Path(__file__).resolve().parents[4] / "database" / "migrations" / "037_ledger_and_account_fixes.sql"
).read_text(encoding="utf-8")
FLAT = " ".join(SQL.split())


def test_037_is_one_transaction():
    assert SQL.lstrip().splitlines()[0].startswith("--")
    assert "BEGIN;" in SQL and SQL.rstrip().endswith("COMMIT;")
    assert FLAT.count("BEGIN;") == 1 and FLAT.count("COMMIT;") == 1


def test_037_provisions_5001_and_backfills_existing_tenants():
    assert "(tid, '5001', 'Operating Expenses', 'পরিচালন ব্যয়', 'expense', true)" in FLAT
    assert "ON CONFLICT (tenant_id, code) DO NOTHING;" in FLAT
    assert "SELECT tenant_data.provision_system_accounts(id) FROM platform.tenants;" in FLAT


def test_037_updates_customer_collection_trigger_to_credit_1100():
    assert "CREATE OR REPLACE FUNCTION tenant_data.apply_customer_collection()" in FLAT
    assert "NEW.tenant_id, '1100', NEW.amount" in FLAT
    assert "VALUES ( NEW.tenant_id, 'AR-CUSTOMER-'" not in FLAT
