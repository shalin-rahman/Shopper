-- U13: a saved money or stock entry is voided, or replaced by a corrected one. Its amount never changes.
BEGIN;

DO $$
DECLARE
    t TEXT;
BEGIN
    FOREACH t IN ARRAY ARRAY[
        'expenses', 'customer_collections', 'supplier_payments', 'invoice_settlements',
        'account_transfers', 'stock_transactions'
    ] LOOP
        EXECUTE format(
            'ALTER TABLE tenant_data.%I '
            'ADD COLUMN IF NOT EXISTS voided_at TIMESTAMPTZ, '
            'ADD COLUMN IF NOT EXISTS voided_by UUID, '
            'ADD COLUMN IF NOT EXISTS void_reason TEXT, '
            'ADD COLUMN IF NOT EXISTS void_request_id UUID, '
            -- The open shift of whoever voided: the money comes back into it, never into a closed one.
            'ADD COLUMN IF NOT EXISTS void_shift_id UUID, '
            'ADD COLUMN IF NOT EXISTS replaces_id UUID', t);
        EXECUTE format('CREATE UNIQUE INDEX IF NOT EXISTS %I ON tenant_data.%I (tenant_id, id)',
                       'uq_' || t || '_tenant_id', t);
        EXECUTE format('ALTER TABLE tenant_data.%I DROP CONSTRAINT IF EXISTS %I', t, t || '_voided_by_fk');
        EXECUTE format(
            'ALTER TABLE tenant_data.%I ADD CONSTRAINT %I FOREIGN KEY (tenant_id, voided_by) '
            'REFERENCES tenant_data.staff (tenant_id, id)', t, t || '_voided_by_fk');
        EXECUTE format('ALTER TABLE tenant_data.%I DROP CONSTRAINT IF EXISTS %I', t, t || '_void_shift_fk');
        EXECUTE format(
            'ALTER TABLE tenant_data.%I ADD CONSTRAINT %I FOREIGN KEY (tenant_id, void_shift_id) '
            'REFERENCES tenant_data.shifts (tenant_id, id)', t, t || '_void_shift_fk');
        -- A row is replaced once, and a request voids one row.
        EXECUTE format('CREATE UNIQUE INDEX IF NOT EXISTS %I ON tenant_data.%I (tenant_id, replaces_id) '
                       'WHERE replaces_id IS NOT NULL', 'uq_' || t || '_replaces', t);
        EXECUTE format('CREATE INDEX IF NOT EXISTS %I ON tenant_data.%I (tenant_id, void_shift_id) '
                       'WHERE void_shift_id IS NOT NULL', 'idx_' || t || '_void_shift', t);
        EXECUTE format('CREATE INDEX IF NOT EXISTS %I ON tenant_data.%I (tenant_id, void_request_id) '
                       'WHERE void_request_id IS NOT NULL', 'idx_' || t || '_void_request', t);
        EXECUTE format('GRANT UPDATE ON tenant_data.%I TO shopper_app', t);
    END LOOP;
END;
$$;

-- An issued bill is corrected by cancelling it and issuing a copy.
ALTER TABLE tenant_data.invoices ADD COLUMN IF NOT EXISTS replaces_id UUID;
CREATE UNIQUE INDEX IF NOT EXISTS uq_invoices_replaces
    ON tenant_data.invoices (tenant_id, replaces_id) WHERE replaces_id IS NOT NULL;

ALTER TABLE tenant_data.expense_categories ADD COLUMN IF NOT EXISTS is_active BOOLEAN NOT NULL DEFAULT true;
GRANT UPDATE ON tenant_data.expense_categories TO shopper_app;

-- A voided repeating expense can be recorded again for its month.
DROP INDEX IF EXISTS tenant_data.uq_expenses_template_month;
CREATE UNIQUE INDEX IF NOT EXISTS uq_expenses_template_month
    ON tenant_data.expenses (tenant_id, template_id, template_month)
    WHERE template_id IS NOT NULL AND voided_at IS NULL;

-- A cancelled or edited payment keeps its number, and the entry that replaces it takes it.
ALTER TABLE tenant_data.supplier_payments DROP CONSTRAINT IF EXISTS supplier_payments_tenant_id_payment_no_key;
CREATE UNIQUE INDEX IF NOT EXISTS uq_supplier_payments_no
    ON tenant_data.supplier_payments (tenant_id, payment_no) WHERE voided_at IS NULL;

-- The request that replaced an issued invoice, so that a repeat answers with the same copy.
ALTER TABLE tenant_data.invoices ADD COLUMN IF NOT EXISTS replace_request_id UUID;

COMMIT;
