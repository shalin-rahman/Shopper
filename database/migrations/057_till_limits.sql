-- What a cashier's till may do on its own.
--   cashier_discount_limit_pct  a larger discount needs a manager's login on the till
--   review_flags                why a manager should look at a synced sale, e.g. ["price_below_list"];
--                               NULL when there is nothing to look at
-- Safe to rerun.

BEGIN;

ALTER TABLE platform.tenant_settings
    ADD COLUMN IF NOT EXISTS cashier_discount_limit_pct NUMERIC(5,2) NOT NULL DEFAULT 5
        CHECK (cashier_discount_limit_pct BETWEEN 0 AND 100);

ALTER TABLE tenant_data.invoices
    ADD COLUMN IF NOT EXISTS review_flags JSONB;

COMMIT;
