-- database/migrations/054_rounding.sql
-- Rounding as a shop setting: how many decimals a sale line, a purchase line and a bill total keep.
-- 2 is whole paisa, as before, so nothing changes for a shop until it chooses. VAT always keeps 2.
-- invoices.rounding is what rounding added to the bill (below 0 when it took off): total_amount was
-- subtotal + total_vat - discount + rounding when the bill was made. It keeps that first value: what
-- a return took back of it is in the credit note's total.
-- Account 5003 "Rounding" gets the difference, for new and for existing shops.
-- Safe to rerun.

BEGIN;

ALTER TABLE platform.tenant_settings
    ADD COLUMN IF NOT EXISTS sale_line_decimals SMALLINT NOT NULL DEFAULT 2,
    ADD COLUMN IF NOT EXISTS purchase_line_decimals SMALLINT NOT NULL DEFAULT 2,
    ADD COLUMN IF NOT EXISTS bill_total_decimals SMALLINT NOT NULL DEFAULT 2;
ALTER TABLE platform.tenant_settings
    DROP CONSTRAINT IF EXISTS tenant_settings_sale_line_decimals_check;
ALTER TABLE platform.tenant_settings
    ADD CONSTRAINT tenant_settings_sale_line_decimals_check CHECK (sale_line_decimals BETWEEN 0 AND 2);
ALTER TABLE platform.tenant_settings
    DROP CONSTRAINT IF EXISTS tenant_settings_purchase_line_decimals_check;
ALTER TABLE platform.tenant_settings
    ADD CONSTRAINT tenant_settings_purchase_line_decimals_check CHECK (purchase_line_decimals BETWEEN 0 AND 2);
ALTER TABLE platform.tenant_settings
    DROP CONSTRAINT IF EXISTS tenant_settings_bill_total_decimals_check;
ALTER TABLE platform.tenant_settings
    ADD CONSTRAINT tenant_settings_bill_total_decimals_check CHECK (bill_total_decimals BETWEEN 0 AND 2);

ALTER TABLE tenant_data.invoices
    ADD COLUMN IF NOT EXISTS rounding NUMERIC(18, 4) NOT NULL DEFAULT 0;

-- The function of 049 with one account more.
CREATE OR REPLACE FUNCTION tenant_data.provision_system_accounts(tid UUID)
RETURNS void AS $$
BEGIN
    INSERT INTO tenant_data.accounts (tenant_id, code, name_en, name_bn, account_type, is_system)
    VALUES
        (tid, '1000', 'Cash', 'নগদ', 'asset', true),
        (tid, '1001', 'Bank', 'ব্যাংক', 'asset', true),
        (tid, '1002', 'Mobile wallet', 'মোবাইল ওয়ালেট', 'asset', true),
        (tid, '1003', 'Card and gateway clearing', 'কার্ড ও গেটওয়ে ক্লিয়ারিং', 'asset', true),
        (tid, '1100', 'Accounts Receivable', 'পাওনা (AR)', 'asset', true),
        (tid, '1200', 'Inventory', 'মজুদ পণ্য', 'asset', true),
        (tid, '1300', 'Input VAT', 'ক্রয়ের ভ্যাট', 'asset', true),
        (tid, '1900', 'Between branches', 'শাখার মধ্যে হিসাব', 'asset', true),
        (tid, '2100', 'Accounts Payable', 'দেনা (AP)', 'liability', true),
        (tid, '2200', 'VAT payable', 'প্রদেয় ভ্যাট', 'liability', true),
        (tid, '2300', 'Customer advances', 'গ্রাহকের অগ্রিম', 'liability', true),
        (tid, '3000', 'Equity', 'মূলধন', 'equity', true),
        (tid, '4000', 'Sales Revenue', 'বিক্রয় আয়', 'revenue', true),
        (tid, '5000', 'Cost of Goods Sold', 'বিক্রয় পণ্যের ব্যয়', 'expense', true),
        (tid, '5001', 'Operating Expenses', 'পরিচালন ব্যয়', 'expense', true),
        (tid, '5002', 'Stock loss and gain', 'মজুদের ক্ষতি ও লাভ', 'expense', true),
        (tid, '5003', 'Rounding', 'রাউন্ডিং', 'expense', true)
    ON CONFLICT (tenant_id, code) DO NOTHING;
END;
$$ LANGUAGE plpgsql;

SELECT tenant_data.provision_system_accounts(id) FROM platform.tenants;

COMMIT;
