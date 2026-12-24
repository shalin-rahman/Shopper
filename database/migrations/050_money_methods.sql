-- database/migrations/050_money_methods.sql
-- How money left the shop: the method of an expense, whether a supplier payment is an advance, and
-- how goods received without a purchase order were paid. Old expenses were all posted as cash.
-- Safe to rerun.

BEGIN;

ALTER TABLE tenant_data.expenses
    ADD COLUMN IF NOT EXISTS payment_method TEXT NOT NULL DEFAULT 'cash';

ALTER TABLE tenant_data.supplier_payments
    ADD COLUMN IF NOT EXISTS is_advance BOOLEAN NOT NULL DEFAULT false;

-- cash, bank, wallet, supplier_credit or owner. NULL on every other stock movement, and on old ones.
ALTER TABLE tenant_data.stock_transactions
    ADD COLUMN IF NOT EXISTS paid_by TEXT;

COMMIT;
