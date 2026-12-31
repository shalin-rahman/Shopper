-- V42: the status a payment changed, so that cancelling the shop's last payment gives it back.
BEGIN;

ALTER TABLE platform.billing_transactions
    ADD COLUMN IF NOT EXISTS previous_status TEXT;

COMMIT;
