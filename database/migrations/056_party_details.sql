-- database/migrations/056_party_details.sql
-- More details of customers and suppliers: the type and delivery address of a customer, how a
-- supplier is paid (bank account, mobile wallet), and custom fields for both, as products have.
-- The customer type is a label for lists; it changes no price.
-- Safe to rerun.

BEGIN;

ALTER TABLE tenant_data.customers
    ADD COLUMN IF NOT EXISTS customer_type TEXT NOT NULL DEFAULT 'retail'
        CHECK (customer_type IN ('retail', 'wholesale')),
    ADD COLUMN IF NOT EXISTS delivery_address TEXT,
    ADD COLUMN IF NOT EXISTS attributes JSONB NOT NULL DEFAULT '{}'::jsonb;

ALTER TABLE tenant_data.suppliers
    ADD COLUMN IF NOT EXISTS trade_license_no TEXT,
    ADD COLUMN IF NOT EXISTS bank_name TEXT,
    ADD COLUMN IF NOT EXISTS bank_branch TEXT,
    ADD COLUMN IF NOT EXISTS bank_account_name TEXT,
    ADD COLUMN IF NOT EXISTS bank_account_no TEXT,
    ADD COLUMN IF NOT EXISTS bank_routing_no TEXT,
    ADD COLUMN IF NOT EXISTS wallet_type TEXT CHECK (wallet_type IN ('bkash', 'nagad', 'rocket')),
    ADD COLUMN IF NOT EXISTS wallet_no TEXT,
    ADD COLUMN IF NOT EXISTS attributes JSONB NOT NULL DEFAULT '{}'::jsonb;

COMMIT;
