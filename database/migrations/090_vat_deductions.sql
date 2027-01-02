-- VAT deducted at source (D55): the part of a supplier's VAT the shop keeps back and pays to the
-- government itself. The deduction is a supplier payment with the method `vat_deducted`, so what is
-- owed, statements and cancelling work as for any payment; this table holds what Mushak 6.6 prints.
-- Additive and safe to rerun.
BEGIN;

-- Running numbers per fiscal year (July to June, named by its first year).
CREATE TABLE IF NOT EXISTS tenant_data.vat_deduction_counters (
    tenant_id UUID NOT NULL REFERENCES platform.tenants (id) ON DELETE CASCADE,
    kind TEXT NOT NULL CHECK (kind IN ('payment', 'certificate')),
    fiscal_year INT NOT NULL,
    last_no INT NOT NULL,
    PRIMARY KEY (tenant_id, kind, fiscal_year)
);

CREATE TABLE IF NOT EXISTS tenant_data.vat_deductions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id UUID NOT NULL REFERENCES platform.tenants (id) ON DELETE CASCADE,
    request_id UUID NOT NULL,
    payment_id UUID NOT NULL,
    supplier_id UUID NOT NULL,
    po_id UUID,
    branch_id UUID,
    deducted_on DATE NOT NULL,
    -- As on the day of the deduction: the certificate must not change when the supplier's record does.
    supplier_name_en TEXT,
    supplier_name_bn TEXT,
    supplier_bin TEXT NOT NULL,
    -- The supplier's Mushak 6.3 papers: number, date, value with VAT, VAT, VAT deducted.
    lines JSONB NOT NULL,
    total_value NUMERIC(18, 2) NOT NULL,
    total_vat NUMERIC(18, 2) NOT NULL,
    total_deducted NUMERIC(18, 2) NOT NULL CHECK (total_deducted > 0),
    -- Empty until the VAT is in the treasury and the certificate is issued.
    certificate_no TEXT,
    issued_on DATE,
    deposit_method TEXT CHECK (deposit_method IN ('return_adjustment', 'treasury_challan', 'book_transfer')),
    deposit_ref TEXT,
    deposited_on DATE,
    issued_by UUID,
    created_by UUID,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT vat_deductions_issued_whole CHECK (
        (certificate_no IS NULL) = (issued_on IS NULL)
        AND (certificate_no IS NULL) = (deposit_method IS NULL)
        AND (certificate_no IS NULL) = (deposited_on IS NULL)
    ),
    UNIQUE (tenant_id, id),
    UNIQUE (tenant_id, request_id),
    UNIQUE (tenant_id, payment_id),
    UNIQUE (tenant_id, certificate_no)
);
CREATE INDEX IF NOT EXISTS vat_deductions_register ON tenant_data.vat_deductions (tenant_id, deducted_on);
CREATE INDEX IF NOT EXISTS vat_deductions_supplier ON tenant_data.vat_deductions (tenant_id, supplier_id);

-- For the tenant-qualified keys below.
CREATE UNIQUE INDEX IF NOT EXISTS supplier_payments_tenant_row ON tenant_data.supplier_payments (tenant_id, id);

ALTER TABLE tenant_data.vat_deductions DROP CONSTRAINT IF EXISTS vat_deductions_payment_fk;
ALTER TABLE tenant_data.vat_deductions ADD CONSTRAINT vat_deductions_payment_fk
    FOREIGN KEY (tenant_id, payment_id) REFERENCES tenant_data.supplier_payments (tenant_id, id);
ALTER TABLE tenant_data.vat_deductions DROP CONSTRAINT IF EXISTS vat_deductions_supplier_fk;
ALTER TABLE tenant_data.vat_deductions ADD CONSTRAINT vat_deductions_supplier_fk
    FOREIGN KEY (tenant_id, supplier_id) REFERENCES tenant_data.suppliers (tenant_id, id);
ALTER TABLE tenant_data.vat_deductions DROP CONSTRAINT IF EXISTS vat_deductions_po_fk;
ALTER TABLE tenant_data.vat_deductions ADD CONSTRAINT vat_deductions_po_fk
    FOREIGN KEY (tenant_id, po_id) REFERENCES tenant_data.purchase_orders (tenant_id, id);
ALTER TABLE tenant_data.vat_deductions DROP CONSTRAINT IF EXISTS vat_deductions_branch_fk;
ALTER TABLE tenant_data.vat_deductions ADD CONSTRAINT vat_deductions_branch_fk
    FOREIGN KEY (tenant_id, branch_id) REFERENCES tenant_data.branches (tenant_id, id);
ALTER TABLE tenant_data.vat_deductions DROP CONSTRAINT IF EXISTS vat_deductions_staff_fk;
ALTER TABLE tenant_data.vat_deductions ADD CONSTRAINT vat_deductions_staff_fk
    FOREIGN KEY (tenant_id, created_by) REFERENCES tenant_data.staff (tenant_id, id);
ALTER TABLE tenant_data.vat_deductions DROP CONSTRAINT IF EXISTS vat_deductions_issuer_fk;
ALTER TABLE tenant_data.vat_deductions ADD CONSTRAINT vat_deductions_issuer_fk
    FOREIGN KEY (tenant_id, issued_by) REFERENCES tenant_data.staff (tenant_id, id);

ALTER TABLE tenant_data.vat_deduction_counters ENABLE ROW LEVEL SECURITY;
ALTER TABLE tenant_data.vat_deduction_counters FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS tenant_isolation_vat_deduction_counters ON tenant_data.vat_deduction_counters;
CREATE POLICY tenant_isolation_vat_deduction_counters ON tenant_data.vat_deduction_counters FOR ALL TO shopper_app
    USING (tenant_id = tenant_data.app_tenant_id());
GRANT SELECT, INSERT, UPDATE ON tenant_data.vat_deduction_counters TO shopper_app;

ALTER TABLE tenant_data.vat_deductions ENABLE ROW LEVEL SECURITY;
ALTER TABLE tenant_data.vat_deductions FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS tenant_isolation_vat_deductions ON tenant_data.vat_deductions;
CREATE POLICY tenant_isolation_vat_deductions ON tenant_data.vat_deductions FOR ALL TO shopper_app
    USING (tenant_id = tenant_data.app_tenant_id());
GRANT SELECT, INSERT, UPDATE ON tenant_data.vat_deductions TO shopper_app;

DROP TRIGGER IF EXISTS trg_audit_vat_deductions ON tenant_data.vat_deductions;
CREATE TRIGGER trg_audit_vat_deductions AFTER INSERT OR UPDATE OR DELETE ON tenant_data.vat_deductions
    FOR EACH ROW EXECUTE FUNCTION tenant_data.audit_row_change_fn();

COMMIT;
