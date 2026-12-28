-- 072: which version of the terms a shop agreed to, and when (V12).
-- NULL: a shop from before this change. It keeps working; its admin agrees on the settings page.
-- On the settings row, so a shop with its own database keeps the answer there, beside its sales.
BEGIN;

ALTER TABLE platform.tenant_settings
    ADD COLUMN IF NOT EXISTS terms_version TEXT,
    ADD COLUMN IF NOT EXISTS terms_accepted_at TIMESTAMPTZ;

ALTER TABLE platform.tenant_settings DROP CONSTRAINT IF EXISTS tenant_settings_terms_both;
ALTER TABLE platform.tenant_settings ADD CONSTRAINT tenant_settings_terms_both
    CHECK ((terms_version IS NULL) = (terms_accepted_at IS NULL));

COMMIT;
