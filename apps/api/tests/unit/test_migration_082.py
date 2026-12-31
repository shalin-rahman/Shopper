"""Static checks on migration 082 (VAT when an advance is received)."""

from pathlib import Path

SQL = (
    Path(__file__).resolve().parents[4] / "database" / "migrations" / "082_invoice_advances.sql"
).read_text(encoding="utf-8")

FLAT = " ".join(SQL.split())


def test_082_is_one_transaction():
    assert "BEGIN;" in SQL and SQL.rstrip().endswith("COMMIT;")


def test_082_table_is_isolated_and_never_deleted():
    assert "CREATE TABLE IF NOT EXISTS tenant_data.invoice_advances" in FLAT
    assert "ALTER TABLE tenant_data.invoice_advances ENABLE ROW LEVEL SECURITY;" in FLAT
    assert "ALTER TABLE tenant_data.invoice_advances FORCE ROW LEVEL SECURITY;" in FLAT
    assert "WITH CHECK (tenant_id = tenant_data.app_tenant_id())" in FLAT
    assert "GRANT SELECT, INSERT, UPDATE ON tenant_data.invoice_advances TO shopper_app;" in FLAT
    assert "REVOKE DELETE ON tenant_data.invoice_advances FROM shopper_app;" in FLAT


def test_082_keys_stay_inside_the_shop():
    for target in ("invoices", "branches", "shifts", "invoice_settlements"):
        assert f"REFERENCES tenant_data.{target} (tenant_id, id)" in FLAT, target
    assert "UNIQUE (tenant_id, request_id)" in FLAT
    assert "UNIQUE (tenant_id, advance_no)" in FLAT


def test_082_advance_settlements_and_shifts():
    assert "CHECK (source IN ('pos', 'legacy_backfill', 'counter', 'collection', 'advance'))" in FLAT
    assert "CREATE TRIGGER trg_set_shift BEFORE INSERT ON tenant_data.invoice_advances" in FLAT
