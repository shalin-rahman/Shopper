-- The text inside the shop's Bangla QR. Bills show it with their amount (plan session V57, decision D56).
BEGIN;
ALTER TABLE platform.tenant_settings ADD COLUMN IF NOT EXISTS bangla_qr TEXT;
COMMIT;
