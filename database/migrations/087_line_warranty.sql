-- The warranty a product was sold with stays on the bill when the product changes later. Older lines have none.
BEGIN;

ALTER TABLE tenant_data.invoice_lines ADD COLUMN IF NOT EXISTS warranty_months INT;
-- A warranty runs from the day of issue. Null on older and till bills: created_at counts there.
ALTER TABLE tenant_data.invoices ADD COLUMN IF NOT EXISTS issued_at TIMESTAMPTZ;

COMMIT;
