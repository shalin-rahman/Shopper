-- database/migrations/048_money_request_id.sql
-- The client's request id on an expense, a supplier payment, a return to a supplier and an
-- account transfer, so a request sent again after a lost answer counts once. Rows without an
-- id are not checked. Safe to rerun.

BEGIN;

ALTER TABLE tenant_data.expenses
    ADD COLUMN IF NOT EXISTS request_id UUID;
CREATE UNIQUE INDEX IF NOT EXISTS uq_expenses_request
    ON tenant_data.expenses (tenant_id, request_id)
    WHERE request_id IS NOT NULL;

ALTER TABLE tenant_data.supplier_payments
    ADD COLUMN IF NOT EXISTS request_id UUID;
CREATE UNIQUE INDEX IF NOT EXISTS uq_supplier_payments_request
    ON tenant_data.supplier_payments (tenant_id, request_id)
    WHERE request_id IS NOT NULL;

ALTER TABLE tenant_data.debit_notes
    ADD COLUMN IF NOT EXISTS request_id UUID;
CREATE UNIQUE INDEX IF NOT EXISTS uq_debit_notes_request
    ON tenant_data.debit_notes (tenant_id, request_id)
    WHERE request_id IS NOT NULL;

ALTER TABLE tenant_data.account_transfers
    ADD COLUMN IF NOT EXISTS request_id UUID;
CREATE UNIQUE INDEX IF NOT EXISTS uq_account_transfers_request
    ON tenant_data.account_transfers (tenant_id, request_id)
    WHERE request_id IS NOT NULL;

COMMIT;
