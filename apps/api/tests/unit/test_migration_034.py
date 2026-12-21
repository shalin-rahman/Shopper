"""Static checks on migration 034 (branch_id on tenant_data.invoices)."""

from pathlib import Path

SQL = (
    Path(__file__).resolve().parents[4] / "database" / "migrations" / "034_invoice_branch.sql"
).read_text(encoding="utf-8")
FLAT = " ".join(SQL.split())


def test_034_is_one_transaction():
    assert SQL.lstrip().splitlines()[0].startswith("--")
    assert "BEGIN;" in SQL and SQL.rstrip().endswith("COMMIT;")
    assert FLAT.count("BEGIN;") == 1 and FLAT.count("COMMIT;") == 1


def test_034_adds_nullable_branch_and_backfills_from_sales_then_main():
    assert "ALTER TABLE tenant_data.invoices ADD COLUMN IF NOT EXISTS branch_id UUID;" in FLAT
    assert "SET NOT NULL" not in FLAT
    sale_idx = FLAT.index("FROM tenant_data.stock_transactions st WHERE st.reference_type = 'sale'")
    main_idx = FLAT.index("FROM tenant_data.branches b WHERE b.tenant_id = i.tenant_id AND b.is_main AND i.branch_id IS NULL;")
    assert sale_idx < main_idx
    assert "AND sale_branch.reference_id = i.id AND i.branch_id IS NULL;" in FLAT


def test_034_uses_tenant_qualified_fk_and_created_index():
    assert "FOREIGN KEY (tenant_id, branch_id) REFERENCES tenant_data.branches (tenant_id, id)" in FLAT
    assert "NOT VALID" in FLAT
    assert "VALIDATE CONSTRAINT invoices_branch_id_tfk;" in FLAT
    assert (
        "CREATE INDEX IF NOT EXISTS idx_invoices_tenant_branch_created "
        "ON tenant_data.invoices (tenant_id, branch_id, created_at);"
    ) in FLAT
