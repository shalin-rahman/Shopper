-- U14 (D39): whether sales reports and the home totals show sales after returns.

BEGIN;

ALTER TABLE platform.tenant_settings
    ADD COLUMN IF NOT EXISTS sales_after_returns BOOLEAN NOT NULL DEFAULT false;

COMMIT;
