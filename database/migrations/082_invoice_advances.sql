-- V32: money taken on a draft sale. VAT on it is due when it is received (D53).
BEGIN;

CREATE TABLE IF NOT EXISTS tenant_data.invoice_advances (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES platform.tenants (id) ON DELETE CASCADE,
    invoice_id UUID NOT NULL,
    branch_id UUID,
    advance_no TEXT NOT NULL,
    amount NUMERIC(18, 4) NOT NULL CHECK (amount > 0),
    vat_amount NUMERIC(18, 4) NOT NULL CHECK (vat_amount >= 0),
    payment_method TEXT NOT NULL,
    reference_no TEXT,
    status TEXT NOT NULL DEFAULT 'held' CHECK (status IN ('held', 'applied', 'returned')),
    request_id UUID NOT NULL,
    received_by UUID,
    shift_id UUID,
    settlement_id UUID,
    return_method TEXT,
    return_request_id UUID,
    returned_by UUID,
    returned_at TIMESTAMPTZ,
    return_shift_id UUID,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (tenant_id, id),
    UNIQUE (tenant_id, request_id),
    UNIQUE (tenant_id, return_request_id),
    UNIQUE (tenant_id, advance_no)
);
CREATE INDEX IF NOT EXISTS idx_invoice_advances_invoice ON tenant_data.invoice_advances (tenant_id, invoice_id);
CREATE INDEX IF NOT EXISTS idx_invoice_advances_shift ON tenant_data.invoice_advances (tenant_id, shift_id)
    WHERE shift_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_invoice_advances_return_shift
    ON tenant_data.invoice_advances (tenant_id, return_shift_id) WHERE return_shift_id IS NOT NULL;

ALTER TABLE tenant_data.invoice_advances DROP CONSTRAINT IF EXISTS invoice_advances_invoice_fk;
ALTER TABLE tenant_data.invoice_advances ADD CONSTRAINT invoice_advances_invoice_fk
    FOREIGN KEY (tenant_id, invoice_id) REFERENCES tenant_data.invoices (tenant_id, id);
ALTER TABLE tenant_data.invoice_advances DROP CONSTRAINT IF EXISTS invoice_advances_branch_fk;
ALTER TABLE tenant_data.invoice_advances ADD CONSTRAINT invoice_advances_branch_fk
    FOREIGN KEY (tenant_id, branch_id) REFERENCES tenant_data.branches (tenant_id, id);
ALTER TABLE tenant_data.invoice_advances DROP CONSTRAINT IF EXISTS invoice_advances_shift_fk;
ALTER TABLE tenant_data.invoice_advances ADD CONSTRAINT invoice_advances_shift_fk
    FOREIGN KEY (tenant_id, shift_id) REFERENCES tenant_data.shifts (tenant_id, id);
ALTER TABLE tenant_data.invoice_advances DROP CONSTRAINT IF EXISTS invoice_advances_return_shift_fk;
ALTER TABLE tenant_data.invoice_advances ADD CONSTRAINT invoice_advances_return_shift_fk
    FOREIGN KEY (tenant_id, return_shift_id) REFERENCES tenant_data.shifts (tenant_id, id);
ALTER TABLE tenant_data.invoice_advances DROP CONSTRAINT IF EXISTS invoice_advances_settlement_fk;
ALTER TABLE tenant_data.invoice_advances ADD CONSTRAINT invoice_advances_settlement_fk
    FOREIGN KEY (tenant_id, settlement_id) REFERENCES tenant_data.invoice_settlements (tenant_id, id);

ALTER TABLE tenant_data.invoice_advances ENABLE ROW LEVEL SECURITY;
ALTER TABLE tenant_data.invoice_advances FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS tenant_isolation_invoice_advances ON tenant_data.invoice_advances;
CREATE POLICY tenant_isolation_invoice_advances ON tenant_data.invoice_advances FOR ALL TO shopper_app
    USING (tenant_id = tenant_data.app_tenant_id())
    WITH CHECK (tenant_id = tenant_data.app_tenant_id());
GRANT SELECT, INSERT, UPDATE ON tenant_data.invoice_advances TO shopper_app;
REVOKE DELETE ON tenant_data.invoice_advances FROM shopper_app;

-- The settlement that moves an advance onto its issued invoice. No money moves then.
ALTER TABLE tenant_data.invoice_settlements DROP CONSTRAINT IF EXISTS invoice_settlements_source_check;
ALTER TABLE tenant_data.invoice_settlements ADD CONSTRAINT invoice_settlements_source_check
    CHECK (source IN ('pos', 'legacy_backfill', 'counter', 'collection', 'advance'));

DROP TRIGGER IF EXISTS trg_set_shift ON tenant_data.invoice_advances;
CREATE TRIGGER trg_set_shift BEFORE INSERT ON tenant_data.invoice_advances FOR EACH ROW
    EXECUTE FUNCTION tenant_data.set_shift_fn();

DROP TRIGGER IF EXISTS trg_audit_invoice_advances ON tenant_data.invoice_advances;
CREATE TRIGGER trg_audit_invoice_advances AFTER INSERT OR DELETE ON tenant_data.invoice_advances
    FOR EACH ROW EXECUTE FUNCTION tenant_data.audit_row_change_fn();
DROP TRIGGER IF EXISTS trg_audit_invoice_advances_update ON tenant_data.invoice_advances;
CREATE TRIGGER trg_audit_invoice_advances_update AFTER UPDATE ON tenant_data.invoice_advances
    FOR EACH ROW WHEN (to_jsonb(OLD) IS DISTINCT FROM to_jsonb(NEW))
    EXECUTE FUNCTION tenant_data.audit_row_change_fn();

COMMIT;
