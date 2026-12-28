-- database/migrations/047_party_tax.sql
-- Tax numbers of suppliers, and the buyer as printed on an invoice. The buyer's details are copied
-- to the invoice when it is issued, so a later edit of the customer does not change old papers.
-- Safe to rerun.

BEGIN;

ALTER TABLE tenant_data.suppliers
    ADD COLUMN IF NOT EXISTS bin TEXT,
    ADD COLUMN IF NOT EXISTS tin TEXT,
    ADD COLUMN IF NOT EXISTS nid TEXT;

ALTER TABLE tenant_data.invoices
    ADD COLUMN IF NOT EXISTS buyer_name_bn TEXT,
    ADD COLUMN IF NOT EXISTS buyer_address_en TEXT,
    ADD COLUMN IF NOT EXISTS buyer_address_bn TEXT,
    ADD COLUMN IF NOT EXISTS buyer_bin TEXT,
    ADD COLUMN IF NOT EXISTS buyer_nid TEXT,
    ADD COLUMN IF NOT EXISTS buyer_tin TEXT;

-- Invoices issued before this take the customer's present details, once: from then on they have a
-- name, so a rerun leaves them alone. Drafts are filled when they are issued.
UPDATE tenant_data.invoices i
SET buyer_name_en = c.name_en,
    buyer_name_bn = c.name_bn,
    phone = COALESCE(i.phone, c.phone),
    buyer_address_en = c.billing_address_en,
    buyer_address_bn = c.billing_address_bn,
    buyer_bin = NULLIF(btrim(c.bin), ''),
    buyer_nid = NULLIF(btrim(c.nid), ''),
    buyer_tin = NULLIF(btrim(c.tin), '')
FROM tenant_data.customers c
WHERE c.tenant_id = i.tenant_id
  AND c.id = i.customer_id
  AND i.status <> 'draft'
  AND i.buyer_name_en IS NULL;

COMMIT;
