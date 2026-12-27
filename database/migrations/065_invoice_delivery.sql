-- R5: where a sale goes, who takes it, who sold it and on what terms; the shop's usual terms.

BEGIN;

ALTER TABLE tenant_data.invoices
    ADD COLUMN IF NOT EXISTS delivery_address TEXT,
    ADD COLUMN IF NOT EXISTS delivered_by TEXT,
    ADD COLUMN IF NOT EXISTS salesperson_id UUID,
    ADD COLUMN IF NOT EXISTS terms TEXT;

ALTER TABLE tenant_data.invoices DROP CONSTRAINT IF EXISTS invoices_salesperson_tfk;
ALTER TABLE tenant_data.invoices
    ADD CONSTRAINT invoices_salesperson_tfk
    FOREIGN KEY (tenant_id, salesperson_id)
    REFERENCES tenant_data.staff (tenant_id, id) ON DELETE NO ACTION;

ALTER TABLE platform.tenant_settings ADD COLUMN IF NOT EXISTS invoice_terms TEXT;

COMMIT;
