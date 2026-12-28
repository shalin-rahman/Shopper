-- database/migrations/046_stock_request_id.sql
-- The client's request id on a stock change made by hand and on a sales return, so a request
-- sent again after a lost answer counts once. Rows without an id are not checked.
-- Safe to rerun.

BEGIN;

ALTER TABLE tenant_data.stock_transactions
    ADD COLUMN IF NOT EXISTS request_id UUID;
CREATE UNIQUE INDEX IF NOT EXISTS uq_stock_transactions_request
    ON tenant_data.stock_transactions (tenant_id, request_id)
    WHERE request_id IS NOT NULL;

ALTER TABLE tenant_data.credit_notes
    ADD COLUMN IF NOT EXISTS request_id UUID;
CREATE UNIQUE INDEX IF NOT EXISTS uq_credit_notes_request
    ON tenant_data.credit_notes (tenant_id, request_id)
    WHERE request_id IS NOT NULL;

COMMIT;
