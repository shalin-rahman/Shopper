"""Static checks on migration 076 (long lists: indexes and updated_at)."""

from pathlib import Path

SQL = (
    Path(__file__).resolve().parents[4] / "database" / "migrations" / "076_long_lists.sql"
).read_text(encoding="utf-8")

FLAT = " ".join(SQL.split())


def test_076_is_one_transaction():
    assert SQL.lstrip().splitlines()[0].startswith("--")
    assert "BEGIN;" in SQL and SQL.rstrip().endswith("COMMIT;")


def test_076_indexes():
    assert "IF NOT EXISTS idx_po_lines_order ON tenant_data.po_lines (tenant_id, po_id);" in FLAT
    assert "ON tenant_data.invoices (tenant_id, created_at DESC, id DESC);" in FLAT


def test_076_touches_what_the_till_syncs():
    assert "ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ NOT NULL DEFAULT now()" in FLAT
    for table in ("products", "product_categories", "product_packs", "stock_levels", "customers", "invoices"):
        assert f"DROP TRIGGER IF EXISTS trg_touch_{table} ON tenant_data.{table};" in FLAT
        assert f"BEFORE UPDATE ON tenant_data.{table} " in FLAT


def test_076_a_stock_change_alone_adds_no_audit_row():
    assert "(to_jsonb(OLD) - 'stock_quantity') IS DISTINCT FROM (to_jsonb(NEW) - 'stock_quantity')" in FLAT
