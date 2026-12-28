"""Static checks on migration 043 (counter payments, collections and refunds on an invoice)."""

from pathlib import Path

from services.migration_service import TENANT_EXPORT_TABLES

SQL = (
    Path(__file__).resolve().parents[4] / "database" / "migrations" / "043_invoice_money.sql"
).read_text(encoding="utf-8")
FLAT = " ".join(SQL.split())


def test_043_is_one_transaction():
    assert SQL.lstrip().splitlines()[0].startswith("--")
    assert SQL.rstrip().endswith("COMMIT;")
    assert FLAT.count("BEGIN;") == 1 and FLAT.count("COMMIT;") == 1


def test_043_can_be_rerun():
    assert FLAT.count("ADD COLUMN ") == FLAT.count("ADD COLUMN IF NOT EXISTS ")
    assert "CREATE TABLE IF NOT EXISTS tenant_data.invoice_refunds" in FLAT
    assert FLAT.count("INDEX ") == FLAT.count("INDEX IF NOT EXISTS ")
    for kind in ("ADD CONSTRAINT", "CREATE TRIGGER", "CREATE POLICY"):
        dropped = {"ADD CONSTRAINT": "DROP CONSTRAINT IF EXISTS", "CREATE TRIGGER": "DROP TRIGGER IF EXISTS",
                   "CREATE POLICY": "DROP POLICY IF EXISTS"}[kind]
        assert FLAT.count(kind) == FLAT.count(dropped)


def test_043_allows_the_new_sources_and_methods():
    assert "CHECK (source IN ('pos', 'legacy_backfill', 'counter', 'collection'))" in FLAT
    assert FLAT.count("CHECK (payment_method IN ('cash', 'bkash', 'nagad', 'rocket', 'bank', 'card'))") == 2


def test_043_refunds_are_isolated_and_append_only():
    assert "ALTER TABLE tenant_data.invoice_refunds FORCE ROW LEVEL SECURITY;" in FLAT
    assert "WITH CHECK (tenant_id = tenant_data.app_tenant_id())" in FLAT
    assert "GRANT SELECT, INSERT ON tenant_data.invoice_refunds TO shopper_app;" in FLAT
    assert "UNIQUE (tenant_id, request_id)" in FLAT
    for column in ("invoice_id", "credit_note_id", "created_by"):
        assert f"FOREIGN KEY (tenant_id, {column})" in FLAT


def test_043_balance_subtracts_both_kinds_of_refund_and_stays_rounded():
    balance = FLAT.split("FUNCTION tenant_data.refresh_invoice_balance")[1]
    assert "FROM tenant_data.payment_refunds r" in balance
    assert "FROM tenant_data.invoice_refunds" in balance
    assert "GREATEST(ROUND(total_amount - v_paid, 2), 0)" in balance


def test_new_links_are_exported_parents_first():
    order = TENANT_EXPORT_TABLES.index
    assert order("customer_collections") < order("invoice_settlements")
    assert order("credit_notes") < order("invoice_refunds")
