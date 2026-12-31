-- A shop may price with VAT inside (shelf and MRP prices). Each bill keeps the way it was made.
BEGIN;

ALTER TABLE platform.tenant_settings
    ADD COLUMN IF NOT EXISTS prices_include_vat BOOLEAN NOT NULL DEFAULT false;

ALTER TABLE tenant_data.invoices
    ADD COLUMN IF NOT EXISTS prices_include_vat BOOLEAN NOT NULL DEFAULT false;

COMMIT;
