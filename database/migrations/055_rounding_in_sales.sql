-- database/migrations/055_rounding_in_sales.sql
-- The rounding of a bill is part of sales income (4000), not of an account of its own. Lines that 054's
-- account 5003 already has move to 4000, with their amounts, days and branches as they are (each move is
-- in the audit log), and 5003 goes. invoices.rounding and the bills stay as they are.
-- Release it with its API: the API of 054 refuses to sell on a rounded bill without 5003.
-- Safe to rerun.

BEGIN;

-- The function of 054 without account 5003.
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

-- The balance trigger runs on new lines only, so the stored balance moves here.
WITH moved AS (
    UPDATE tenant_data.ledger_entries l
    SET account_code = '4000'
    FROM tenant_data.accounts a
    WHERE a.tenant_id = l.tenant_id AND a.code = '5003' AND a.is_system AND l.account_code = '5003'
    RETURNING l.tenant_id, COALESCE(l.debit, 0) - COALESCE(l.credit, 0) AS net
)
UPDATE tenant_data.accounts a
SET current_balance = a.current_balance + m.net
FROM (SELECT tenant_id, SUM(net) AS net FROM moved GROUP BY tenant_id) m
WHERE a.tenant_id = m.tenant_id AND a.code = '4000';

DELETE FROM tenant_data.accounts WHERE code = '5003' AND is_system;

COMMIT;
