-- 074: how many days a sale that the server has stays on the phone that made it (V14).
--   phone_sale_days  30, 90 or 365; 0 means the phone never removes a sale
-- Safe to rerun.
BEGIN;

ALTER TABLE platform.tenant_settings
    ADD COLUMN IF NOT EXISTS phone_sale_days INTEGER NOT NULL DEFAULT 30;

ALTER TABLE platform.tenant_settings DROP CONSTRAINT IF EXISTS tenant_settings_phone_sale_days;
ALTER TABLE platform.tenant_settings ADD CONSTRAINT tenant_settings_phone_sale_days
    CHECK (phone_sale_days IN (0, 30, 90, 365));

COMMIT;
