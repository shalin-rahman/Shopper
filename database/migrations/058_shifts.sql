-- database/migrations/058_shifts.sql
-- Cashier shifts and the cash counted at their end. A record that moves money takes the open shift of
-- the staff member who writes it (app.changed_by). Till sales name their own shift, so a sale of an
-- old till, or of a till without a shift, has none. NULL is allowed everywhere.
-- The closing figures are kept; a sale that arrives later puts the new ones beside them.
-- Safe to rerun.

BEGIN;

CREATE TABLE IF NOT EXISTS tenant_data.shifts (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id UUID NOT NULL REFERENCES platform.tenants (id) ON DELETE CASCADE,
    branch_id UUID NOT NULL,
    staff_id UUID NOT NULL,
    opened_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    opening_cash NUMERIC(18, 4) NOT NULL CHECK (opening_cash >= 0),
    closed_at TIMESTAMPTZ,
    counted_cash NUMERIC(18, 4) CHECK (counted_cash >= 0),
    expected_cash NUMERIC(18, 4),
    difference NUMERIC(18, 4),
    note TEXT,
    closed_by UUID,
    changed_after_close BOOLEAN NOT NULL DEFAULT false,
    late_expected_cash NUMERIC(18, 4),
    late_difference NUMERIC(18, 4),
    UNIQUE (tenant_id, id)
);
CREATE UNIQUE INDEX IF NOT EXISTS uq_shifts_open
    ON tenant_data.shifts (tenant_id, staff_id) WHERE closed_at IS NULL;
CREATE INDEX IF NOT EXISTS idx_shifts_opened ON tenant_data.shifts (tenant_id, opened_at);

ALTER TABLE tenant_data.shifts ENABLE ROW LEVEL SECURITY;
ALTER TABLE tenant_data.shifts FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS tenant_isolation_shifts ON tenant_data.shifts;
CREATE POLICY tenant_isolation_shifts ON tenant_data.shifts FOR ALL TO shopper_app
    USING (tenant_id = tenant_data.app_tenant_id());
GRANT SELECT, INSERT, UPDATE ON tenant_data.shifts TO shopper_app;

ALTER TABLE tenant_data.shifts DROP CONSTRAINT IF EXISTS shifts_branch_fk;
ALTER TABLE tenant_data.shifts ADD CONSTRAINT shifts_branch_fk
    FOREIGN KEY (tenant_id, branch_id) REFERENCES tenant_data.branches (tenant_id, id);
ALTER TABLE tenant_data.shifts DROP CONSTRAINT IF EXISTS shifts_staff_fk;
ALTER TABLE tenant_data.shifts ADD CONSTRAINT shifts_staff_fk
    FOREIGN KEY (tenant_id, staff_id) REFERENCES tenant_data.staff (tenant_id, id);

-- The cash paid for goods received, which the movement's cost cannot tell.
ALTER TABLE tenant_data.stock_transactions
    ADD COLUMN IF NOT EXISTS paid_amount NUMERIC(18, 4);

CREATE OR REPLACE FUNCTION tenant_data.set_shift_fn() RETURNS TRIGGER LANGUAGE plpgsql AS $$
DECLARE
    staff TEXT := NULLIF(current_setting('app.changed_by', true), '');
BEGIN
    IF NEW.shift_id IS NOT NULL THEN
        RETURN NEW;
    END IF;
    -- A collection tied to an invoice is the money of the collection, not of whoever ties it.
    IF TG_TABLE_NAME = 'invoice_settlements' THEN
        IF NEW.source = 'collection' THEN
            SELECT c.shift_id INTO NEW.shift_id FROM tenant_data.customer_collections c
            WHERE c.id = NEW.collection_id;
            RETURN NEW;
        END IF;
    END IF;
    IF staff IS NULL THEN
        RETURN NEW;
    END IF;
    -- Money waits for a shift that is being closed. The audit trigger takes the same lock.
    -- A bill moves no money, and is written before its products are locked, so it takes no lock.
    IF TG_TABLE_NAME NOT IN ('invoices', 'credit_notes') THEN
        PERFORM pg_advisory_xact_lock(hashtextextended(NEW.tenant_id::text, 0));
    END IF;
    SELECT s.id INTO NEW.shift_id FROM tenant_data.shifts s
    WHERE s.tenant_id = NEW.tenant_id AND s.staff_id = staff::uuid AND s.closed_at IS NULL;
    RETURN NEW;
END;
$$;

DO $$
DECLARE
    t TEXT;
    only_for TEXT;
BEGIN
    FOREACH t IN ARRAY ARRAY[
        'invoices', 'credit_notes', 'invoice_settlements', 'invoice_refunds', 'customer_collections',
        'expenses', 'supplier_payments', 'stock_transactions', 'account_transfers'
    ] LOOP
        EXECUTE format('ALTER TABLE tenant_data.%I ADD COLUMN IF NOT EXISTS shift_id UUID', t);
        EXECUTE format('ALTER TABLE tenant_data.%I DROP CONSTRAINT IF EXISTS %I', t, t || '_shift_fk');
        EXECUTE format(
            'ALTER TABLE tenant_data.%I ADD CONSTRAINT %I FOREIGN KEY (tenant_id, shift_id) '
            'REFERENCES tenant_data.shifts (tenant_id, id)', t, t || '_shift_fk');
        EXECUTE format(
            'CREATE INDEX IF NOT EXISTS %I ON tenant_data.%I (tenant_id, shift_id) WHERE shift_id IS NOT NULL',
            'idx_' || t || '_shift', t);
        -- Till records carry their own shift.
        only_for := CASE t
            WHEN 'invoices' THEN 'WHEN (NEW.source_order_id IS NULL)'
            WHEN 'invoice_settlements' THEN 'WHEN (NEW.source <> ''pos'')'
            WHEN 'stock_transactions' THEN 'WHEN (NEW.paid_by = ''cash'')'
            ELSE ''
        END;
        EXECUTE format('DROP TRIGGER IF EXISTS trg_set_shift ON tenant_data.%I', t);
        EXECUTE format(
            'CREATE TRIGGER trg_set_shift BEFORE INSERT ON tenant_data.%I FOR EACH ROW %s '
            'EXECUTE FUNCTION tenant_data.set_shift_fn()', t, only_for);
    END LOOP;
END;
$$;

COMMIT;
