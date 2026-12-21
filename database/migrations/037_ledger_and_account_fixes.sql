-- database/migrations/037_ledger_and_account_fixes.sql
-- Adds Operating Expenses system account ('5001') and fixes customer collection
-- ledger credits to post to Accounts Receivable ('1100') instead of AR-CUSTOMER-*.
-- Safe to rerun.

BEGIN;

CREATE OR REPLACE FUNCTION tenant_data.provision_system_accounts(tid UUID)
RETURNS void AS $$
BEGIN
    INSERT INTO tenant_data.accounts (tenant_id, code, name_en, name_bn, account_type, is_system)
    VALUES
        (tid, '1000', 'Cash', 'নগদ', 'asset', true),
        (tid, '1001', 'Bank', 'ব্যাংক', 'asset', true),
        (tid, '1100', 'Accounts Receivable', 'পাওনা (AR)', 'asset', true),
        (tid, '2100', 'Accounts Payable', 'দেনা (AP)', 'liability', true),
        (tid, '3000', 'Equity', 'মূলধন', 'equity', true),
        (tid, '4000', 'Sales Revenue', 'বিক্রয় আয়', 'revenue', true),
        (tid, '5000', 'Cost of Goods Sold', 'বিক্রয় পণ্যের ব্যয়', 'expense', true),
        (tid, '5001', 'Operating Expenses', 'পরিচালন ব্যয়', 'expense', true)
    ON CONFLICT (tenant_id, code) DO NOTHING;
END;
$$ LANGUAGE plpgsql;

-- Backfill '5001' for all existing tenants
SELECT tenant_data.provision_system_accounts(id) FROM platform.tenants;

-- Recompute any orphaned historical 'EXPENSE' / 'AR-CUSTOMER-*' ledger account codes onto '5001' / '1100'
UPDATE tenant_data.ledger_entries
SET account_code = '5001'
WHERE reference_type = 'expense'
  AND account_code = 'EXPENSE';

UPDATE tenant_data.ledger_entries
SET account_code = '1100'
WHERE reference_type = 'collection'
  AND account_code LIKE 'AR-CUSTOMER-%';

CREATE OR REPLACE FUNCTION tenant_data.apply_customer_collection()
RETURNS TRIGGER AS $$
BEGIN
    INSERT INTO tenant_data.ledger_entries (
        tenant_id, account_code, credit, description, reference_type, reference_id
    )
    VALUES (
        NEW.tenant_id, '1100', NEW.amount, 'Collection: ' || NEW.payment_method, 'collection', NEW.id
    );
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

COMMIT;
