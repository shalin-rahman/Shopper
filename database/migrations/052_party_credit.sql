-- database/migrations/052_party_credit.sql
-- Credit terms and opening dues of customers and suppliers. An opening due (what was owed before the
-- shop used Shopper) is an issued invoice or a received purchase order with is_opening: it is owed and
-- paid like any other, but it is no sale, no purchase and has no VAT.
-- Which limit counts for a customer: none may be owed when credit_allowed is false; no limit when
-- credit_unlimited; else credit_limit; else the shop's default_credit_limit. An empty default means no
-- limit, so nothing changes for a shop until it chooses one.
-- Safe to rerun.

BEGIN;

ALTER TABLE platform.tenant_settings
    ADD COLUMN IF NOT EXISTS default_credit_limit NUMERIC(18, 4);
ALTER TABLE platform.tenant_settings
    DROP CONSTRAINT IF EXISTS tenant_settings_default_credit_limit_check;
ALTER TABLE platform.tenant_settings
    ADD CONSTRAINT tenant_settings_default_credit_limit_check CHECK (default_credit_limit >= 0);

ALTER TABLE tenant_data.customers
    ADD COLUMN IF NOT EXISTS credit_allowed BOOLEAN NOT NULL DEFAULT true,
    ADD COLUMN IF NOT EXISTS credit_unlimited BOOLEAN NOT NULL DEFAULT false,
    ADD COLUMN IF NOT EXISTS credit_limit NUMERIC(18, 4);
ALTER TABLE tenant_data.customers
    DROP CONSTRAINT IF EXISTS customers_credit_limit_check;
ALTER TABLE tenant_data.customers
    ADD CONSTRAINT customers_credit_limit_check
    CHECK (credit_limit >= 0 AND NOT (credit_unlimited AND credit_limit IS NOT NULL));

ALTER TABLE tenant_data.suppliers
    ADD COLUMN IF NOT EXISTS payment_terms_days INTEGER;
ALTER TABLE tenant_data.suppliers
    DROP CONSTRAINT IF EXISTS suppliers_payment_terms_days_check;
ALTER TABLE tenant_data.suppliers
    ADD CONSTRAINT suppliers_payment_terms_days_check CHECK (payment_terms_days BETWEEN 0 AND 3650);

-- opening_request_id is the last request that set the opening due, so a retry changes nothing.
-- over_credit_limit marks a sale that took its customer above the limit: a till sale, which is never
-- refused, or an invoice that a manager allowed.
ALTER TABLE tenant_data.invoices
    ADD COLUMN IF NOT EXISTS is_opening BOOLEAN NOT NULL DEFAULT false,
    ADD COLUMN IF NOT EXISTS opening_request_id UUID,
    ADD COLUMN IF NOT EXISTS over_credit_limit BOOLEAN NOT NULL DEFAULT false;
ALTER TABLE tenant_data.purchase_orders
    ADD COLUMN IF NOT EXISTS is_opening BOOLEAN NOT NULL DEFAULT false,
    ADD COLUMN IF NOT EXISTS opening_request_id UUID;

-- One opening due for each customer and supplier.
CREATE UNIQUE INDEX IF NOT EXISTS uq_invoices_opening
    ON tenant_data.invoices (tenant_id, customer_id) WHERE is_opening;
CREATE UNIQUE INDEX IF NOT EXISTS uq_purchase_orders_opening
    ON tenant_data.purchase_orders (tenant_id, supplier_id) WHERE is_opening;
CREATE UNIQUE INDEX IF NOT EXISTS uq_invoices_opening_request
    ON tenant_data.invoices (tenant_id, opening_request_id) WHERE opening_request_id IS NOT NULL;
CREATE UNIQUE INDEX IF NOT EXISTS uq_purchase_orders_opening_request
    ON tenant_data.purchase_orders (tenant_id, opening_request_id) WHERE opening_request_id IS NOT NULL;

-- A statement reads the day an invoice was issued, or an order received, from its journal.
CREATE INDEX IF NOT EXISTS idx_ledger_entries_reference
    ON tenant_data.ledger_entries (tenant_id, reference_type, reference_id);

COMMIT;
