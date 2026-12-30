-- VAT forms (V31): which forms the shop uses (D45), the address on Mushak 6.3 (D46), and
-- whether the till receipt is the 6.3 (D47). address_on_63 replaces mushak_branch_line (061),
-- which stays for an API still running during the release and is read no more.
BEGIN;

ALTER TABLE platform.tenant_settings
    ADD COLUMN IF NOT EXISTS vat_forms TEXT[] NOT NULL DEFAULT '{6.2.1,6.10}'
        CHECK (vat_forms <@ ARRAY['6.1', '6.2.1', '6.5', '6.10']),
    ADD COLUMN IF NOT EXISTS address_on_63 TEXT NOT NULL DEFAULT 'registered_branch'
        CHECK (address_on_63 IN ('registered_branch', 'registered', 'branch')),
    ADD COLUMN IF NOT EXISTS till_receipt_63 BOOLEAN NOT NULL DEFAULT true;

UPDATE platform.tenant_settings
   SET address_on_63 = 'registered', mushak_branch_line = true
 WHERE NOT mushak_branch_line;

COMMIT;
