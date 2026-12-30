-- VAT after the bill discount (V30, D44): each line's share of the discount, so papers,
-- registers and returns read it and never work it out again. NULL on lines saved before:
-- their VAT was on the full value, and they are not changed.
BEGIN;

ALTER TABLE tenant_data.invoice_lines ADD COLUMN IF NOT EXISTS discount_share NUMERIC(15, 2);

COMMIT;
