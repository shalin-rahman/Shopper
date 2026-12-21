-- database/migrations/034_invoice_branch.sql
-- Store each invoice's originating branch so issue, cancel, and sales returns use that branch
-- rather than the caller's request branch. Nullable for rows belonging to tenants with no branch.
-- Safe to rerun.

BEGIN;

ALTER TABLE tenant_data.invoices
    ADD COLUMN IF NOT EXISTS branch_id UUID;

UPDATE tenant_data.invoices i
SET branch_id = sale_branch.branch_id
FROM (
    SELECT DISTINCT ON (st.tenant_id, st.reference_id)
        st.tenant_id,
        st.reference_id,
        st.branch_id
    FROM tenant_data.stock_transactions st
    WHERE st.reference_type = 'sale'
      AND st.reference_id IS NOT NULL
      AND st.branch_id IS NOT NULL
    ORDER BY st.tenant_id, st.reference_id, st.created_at, st.id
) sale_branch
WHERE sale_branch.tenant_id = i.tenant_id
  AND sale_branch.reference_id = i.id
  AND i.branch_id IS NULL;

-- Drafts stay NULL: issue gives them the issuer's branch, as it did before this migration.
UPDATE tenant_data.invoices i
SET branch_id = b.id
FROM tenant_data.branches b
WHERE b.tenant_id = i.tenant_id
  AND b.is_main
  AND i.branch_id IS NULL
  AND i.status <> 'draft';

-- A tenant without a main branch falls back to its oldest branch.
UPDATE tenant_data.invoices i
SET branch_id = first_branch.id
FROM (
    SELECT DISTINCT ON (b.tenant_id) b.tenant_id, b.id
    FROM tenant_data.branches b
    ORDER BY b.tenant_id, b.created_at, b.id
) first_branch
WHERE first_branch.tenant_id = i.tenant_id
  AND i.branch_id IS NULL
  AND i.status <> 'draft';

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_index i
        WHERE i.indrelid = 'tenant_data.branches'::regclass
          AND i.indisunique
          AND pg_get_indexdef(i.indexrelid) LIKE '%(tenant_id, id)'
    ) THEN
        CREATE UNIQUE INDEX uq_branches_tenant_id_id
            ON tenant_data.branches (tenant_id, id);
    END IF;

    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conrelid = 'tenant_data.invoices'::regclass
          AND conname = 'invoices_branch_id_tfk'
    ) THEN
        ALTER TABLE tenant_data.invoices
            ADD CONSTRAINT invoices_branch_id_tfk
            FOREIGN KEY (tenant_id, branch_id)
            REFERENCES tenant_data.branches (tenant_id, id)
            ON DELETE NO ACTION;
    END IF;
END $$;

CREATE INDEX IF NOT EXISTS idx_invoices_tenant_branch_created
    ON tenant_data.invoices (tenant_id, branch_id, created_at);

COMMIT;
