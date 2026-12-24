-- database/migrations/049_ledger_posting.sql
-- The ledger takes whole journals from services/ledger.py: one journal_id per event, with its business
-- date, branch and staff member. New accounts for wallets, cards, stock, VAT, advances and money that
-- one branch holds for another. The collection trigger goes: the API now posts both sides itself.
-- Stop the old API first: without the trigger it would post only one side of a collection.
-- Safe to rerun.

BEGIN;

ALTER TABLE tenant_data.ledger_entries
    ADD COLUMN IF NOT EXISTS journal_id UUID,
    ADD COLUMN IF NOT EXISTS entry_date DATE,
    ADD COLUMN IF NOT EXISTS branch_id UUID,
    ADD COLUMN IF NOT EXISTS created_by UUID;

-- Old rows get the Bangladesh date they were written on. The audit trigger would log one row for each.
ALTER TABLE tenant_data.ledger_entries DISABLE TRIGGER trg_audit_ledger_entries;
UPDATE tenant_data.ledger_entries
SET entry_date = (created_at AT TIME ZONE 'Asia/Dhaka')::date
WHERE entry_date IS NULL;
ALTER TABLE tenant_data.ledger_entries ENABLE TRIGGER trg_audit_ledger_entries;

-- CURRENT_DATE is the Bangladesh date inside a shop transaction (core/tenant_context.py).
ALTER TABLE tenant_data.ledger_entries ALTER COLUMN entry_date SET DEFAULT CURRENT_DATE;
ALTER TABLE tenant_data.ledger_entries ALTER COLUMN entry_date SET NOT NULL;

ALTER TABLE tenant_data.ledger_entries
    DROP CONSTRAINT IF EXISTS ledger_entries_branch_id_tfk;
ALTER TABLE tenant_data.ledger_entries
    ADD CONSTRAINT ledger_entries_branch_id_tfk
    FOREIGN KEY (tenant_id, branch_id)
    REFERENCES tenant_data.branches (tenant_id, id) ON DELETE NO ACTION;

ALTER TABLE tenant_data.ledger_entries
    DROP CONSTRAINT IF EXISTS ledger_entries_created_by_tfk;
ALTER TABLE tenant_data.ledger_entries
    ADD CONSTRAINT ledger_entries_created_by_tfk
    FOREIGN KEY (tenant_id, created_by)
    REFERENCES tenant_data.staff (tenant_id, id) ON DELETE NO ACTION;

CREATE INDEX IF NOT EXISTS idx_ledger_entries_date_account
    ON tenant_data.ledger_entries (tenant_id, entry_date, account_code);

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
        (tid, '5002', 'Stock loss and gain', 'মজুদের ক্ষতি ও লাভ', 'expense', true)
    ON CONFLICT (tenant_id, code) DO NOTHING;
END;
$$ LANGUAGE plpgsql;

SELECT tenant_data.provision_system_accounts(id) FROM platform.tenants;

DROP TRIGGER IF EXISTS trg_customer_collection_ledger ON tenant_data.customer_collections;
DROP FUNCTION IF EXISTS tenant_data.apply_customer_collection();

COMMIT;
