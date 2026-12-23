-- 038: what a shop prints on its invoices: contact, licences, bank and mobile wallet numbers.
BEGIN;

ALTER TABLE platform.tenant_settings
    ADD COLUMN IF NOT EXISTS address_en TEXT,
    ADD COLUMN IF NOT EXISTS address_bn TEXT,
    ADD COLUMN IF NOT EXISTS phone TEXT,
    ADD COLUMN IF NOT EXISTS email TEXT,
    ADD COLUMN IF NOT EXISTS website TEXT,
    ADD COLUMN IF NOT EXISTS tin TEXT,
    ADD COLUMN IF NOT EXISTS trade_license_no TEXT,
    ADD COLUMN IF NOT EXISTS invoice_footer_en TEXT,
    ADD COLUMN IF NOT EXISTS invoice_footer_bn TEXT,
    ADD COLUMN IF NOT EXISTS bank_name TEXT,
    ADD COLUMN IF NOT EXISTS bank_branch TEXT,
    ADD COLUMN IF NOT EXISTS bank_account_name TEXT,
    ADD COLUMN IF NOT EXISTS bank_account_no TEXT,
    ADD COLUMN IF NOT EXISTS bank_routing_no TEXT,
    ADD COLUMN IF NOT EXISTS pay_bkash_no TEXT,
    ADD COLUMN IF NOT EXISTS pay_nagad_no TEXT,
    ADD COLUMN IF NOT EXISTS pay_rocket_no TEXT;

COMMIT;
