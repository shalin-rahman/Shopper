-- Quotations (D55): a priced offer with its own number. It moves no stock, posts nothing and is
-- in no sales or VAT figure; "make invoice" makes one draft sale from it.
-- Additive and safe to rerun.
BEGIN;

ALTER TABLE platform.tenant_settings
    ADD COLUMN IF NOT EXISTS quotation_days INT NOT NULL DEFAULT 7;
ALTER TABLE platform.tenant_settings DROP CONSTRAINT IF EXISTS tenant_settings_quotation_days;
ALTER TABLE platform.tenant_settings ADD CONSTRAINT tenant_settings_quotation_days
    CHECK (quotation_days BETWEEN 1 AND 365);

-- Each shop's own running quotation number per day.
CREATE TABLE IF NOT EXISTS tenant_data.quotation_counters (
    tenant_id UUID NOT NULL REFERENCES platform.tenants (id) ON DELETE CASCADE,
    day DATE NOT NULL,
    last_no INT NOT NULL,
    PRIMARY KEY (tenant_id, day)
);

CREATE TABLE IF NOT EXISTS tenant_data.quotations (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id UUID NOT NULL REFERENCES platform.tenants (id) ON DELETE CASCADE,
    request_id UUID NOT NULL,
    quotation_no TEXT NOT NULL,
    branch_id UUID,
    customer_id UUID,
    -- What was sent, so the invoice is made from the same prices, discount and terms.
    body JSONB NOT NULL,
    -- The lines as quoted, with the product and pack names of that day.
    lines JSONB NOT NULL,
    prices_include_vat BOOLEAN NOT NULL,
    -- The shop's rounding on that day, used again for the invoice made from it.
    sale_line_decimals SMALLINT NOT NULL,
    bill_total_decimals SMALLINT NOT NULL,
    -- The sum of the lines and the discount as typed: VAT is inside both when prices include it.
    subtotal NUMERIC(18, 2) NOT NULL,
    discount NUMERIC(18, 2) NOT NULL DEFAULT 0,
    total_vat NUMERIC(18, 2) NOT NULL,
    rounding NUMERIC(18, 2) NOT NULL DEFAULT 0,
    total_amount NUMERIC(18, 2) NOT NULL,
    terms TEXT,
    valid_until DATE NOT NULL,
    invoice_id UUID,
    created_by UUID,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (tenant_id, id),
    UNIQUE (tenant_id, request_id),
    UNIQUE (tenant_id, quotation_no)
);
CREATE INDEX IF NOT EXISTS quotations_list ON tenant_data.quotations (tenant_id, created_at DESC);
CREATE INDEX IF NOT EXISTS quotations_invoice ON tenant_data.quotations (tenant_id, invoice_id);

ALTER TABLE tenant_data.quotations DROP CONSTRAINT IF EXISTS quotations_branch_fk;
ALTER TABLE tenant_data.quotations ADD CONSTRAINT quotations_branch_fk
    FOREIGN KEY (tenant_id, branch_id) REFERENCES tenant_data.branches (tenant_id, id);
ALTER TABLE tenant_data.quotations DROP CONSTRAINT IF EXISTS quotations_customer_fk;
ALTER TABLE tenant_data.quotations ADD CONSTRAINT quotations_customer_fk
    FOREIGN KEY (tenant_id, customer_id) REFERENCES tenant_data.customers (tenant_id, id);
ALTER TABLE tenant_data.quotations DROP CONSTRAINT IF EXISTS quotations_invoice_fk;
ALTER TABLE tenant_data.quotations ADD CONSTRAINT quotations_invoice_fk
    FOREIGN KEY (tenant_id, invoice_id) REFERENCES tenant_data.invoices (tenant_id, id);
ALTER TABLE tenant_data.quotations DROP CONSTRAINT IF EXISTS quotations_staff_fk;
ALTER TABLE tenant_data.quotations ADD CONSTRAINT quotations_staff_fk
    FOREIGN KEY (tenant_id, created_by) REFERENCES tenant_data.staff (tenant_id, id);

ALTER TABLE tenant_data.quotation_counters ENABLE ROW LEVEL SECURITY;
ALTER TABLE tenant_data.quotation_counters FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS tenant_isolation_quotation_counters ON tenant_data.quotation_counters;
CREATE POLICY tenant_isolation_quotation_counters ON tenant_data.quotation_counters FOR ALL TO shopper_app
    USING (tenant_id = tenant_data.app_tenant_id());
GRANT SELECT, INSERT, UPDATE ON tenant_data.quotation_counters TO shopper_app;

ALTER TABLE tenant_data.quotations ENABLE ROW LEVEL SECURITY;
ALTER TABLE tenant_data.quotations FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS tenant_isolation_quotations ON tenant_data.quotations;
CREATE POLICY tenant_isolation_quotations ON tenant_data.quotations FOR ALL TO shopper_app
    USING (tenant_id = tenant_data.app_tenant_id());
GRANT SELECT, INSERT, UPDATE ON tenant_data.quotations TO shopper_app;

DROP TRIGGER IF EXISTS trg_audit_quotations ON tenant_data.quotations;
CREATE TRIGGER trg_audit_quotations AFTER INSERT OR UPDATE OR DELETE ON tenant_data.quotations
    FOR EACH ROW EXECUTE FUNCTION tenant_data.audit_row_change_fn();

COMMIT;
