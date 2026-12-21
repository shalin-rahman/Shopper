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
    main_idx = FLAT.index(
        "FROM tenant_data.branches b WHERE b.tenant_id = i.tenant_id AND b.is_main "
        "AND i.branch_id IS NULL AND i.status <> 'draft';"
    )
    oldest_idx = FLAT.index(
        "ORDER BY b.tenant_id, b.created_at, b.id ) first_branch WHERE first_branch.tenant_id = i.tenant_id "
        "AND i.branch_id IS NULL AND i.status <> 'draft';"
    )
    assert sale_idx < main_idx < oldest_idx
    assert "AND sale_branch.reference_id = i.id AND i.branch_id IS NULL;" in FLAT


def test_034_leaves_old_drafts_without_a_branch():
    # issue_invoice gives a NULL-branch draft the issuer's branch; main would be wrong for other branches.
    backfill = FLAT[FLAT.index("SET branch_id = b.id"):FLAT.index("DO $$")]
    assert backfill.count("i.status <> 'draft'") == 2


def test_034_uses_tenant_qualified_fk_and_created_index():
    assert "FOREIGN KEY (tenant_id, branch_id) REFERENCES tenant_data.branches (tenant_id, id)" in FLAT
    # One transaction holds the lock until COMMIT anyway, so NOT VALID + VALIDATE would gain nothing.
    assert "NOT VALID" not in FLAT
    assert "ON DELETE NO ACTION; END IF;" in FLAT
    assert (
        "CREATE INDEX IF NOT EXISTS idx_invoices_tenant_branch_created "
        "ON tenant_data.invoices (tenant_id, branch_id, created_at);"
    ) in FLAT
