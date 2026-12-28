-- database/migrations/045_product_manufacturer.sql
-- Who makes the product, next to its brand (039). The shared brand list is in
-- apps/api/services/brand_data.py; a shop can also type its own.
-- Safe to rerun.

BEGIN;

ALTER TABLE tenant_data.products
    ADD COLUMN IF NOT EXISTS manufacturer TEXT;

COMMIT;
