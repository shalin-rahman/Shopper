-- 073: how old a till's product list may get before the till says so, in hours (V10).
--   catalog_note_hours  older than this: the till shows the time of its prices
--   catalog_warn_hours  older than this: it warns and offers a refresh; a sale is never stopped
-- Safe to rerun.
BEGIN;

ALTER TABLE platform.tenant_settings
    ADD COLUMN IF NOT EXISTS catalog_note_hours SMALLINT NOT NULL DEFAULT 1,
    ADD COLUMN IF NOT EXISTS catalog_warn_hours SMALLINT NOT NULL DEFAULT 24;

ALTER TABLE platform.tenant_settings DROP CONSTRAINT IF EXISTS tenant_settings_catalog_hours;
ALTER TABLE platform.tenant_settings ADD CONSTRAINT tenant_settings_catalog_hours
    CHECK (catalog_note_hours >= 1 AND catalog_note_hours < catalog_warn_hours AND catalog_warn_hours <= 720);

COMMIT;
