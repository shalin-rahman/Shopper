-- A branch's own details on papers.
--   branches.address_en, address_bn, phone  printed for the branch's sales; empty: the shop's
--   branches.manager_id                     a staff member of the shop. No foreign key:
--                                           staff.branch_id already points here, and a cycle
--                                           would break the shop copy. The API checks it.
--   tenant_settings.mushak_branch_line      name the branch on a line of its own on the Mushak form
-- Safe to rerun.

BEGIN;

ALTER TABLE tenant_data.branches
    ADD COLUMN IF NOT EXISTS address_en TEXT,
    ADD COLUMN IF NOT EXISTS address_bn TEXT,
    ADD COLUMN IF NOT EXISTS phone TEXT,
    ADD COLUMN IF NOT EXISTS manager_id UUID;

ALTER TABLE platform.tenant_settings
    ADD COLUMN IF NOT EXISTS mushak_branch_line BOOLEAN NOT NULL DEFAULT true;

COMMIT;
