-- 039: product details (brand, size, colour, model, supplier and more, plus the shop's own
-- custom fields). Variants of one style share variant_group.
BEGIN;

ALTER TABLE tenant_data.products
    ADD COLUMN IF NOT EXISTS brand TEXT,
    ADD COLUMN IF NOT EXISTS size TEXT,
    ADD COLUMN IF NOT EXISTS color TEXT,
    ADD COLUMN IF NOT EXISTS variant_group UUID,
    ADD COLUMN IF NOT EXISTS model TEXT,
    ADD COLUMN IF NOT EXISTS material TEXT,
    ADD COLUMN IF NOT EXISTS supplier_id UUID,
    ADD COLUMN IF NOT EXISTS hs_code TEXT,
    ADD COLUMN IF NOT EXISTS shelf_location TEXT,
    ADD COLUMN IF NOT EXISTS warranty_months INT,
    ADD COLUMN IF NOT EXISTS reorder_level NUMERIC(18, 4),
    ADD COLUMN IF NOT EXISTS attributes JSONB NOT NULL DEFAULT '{}'::jsonb;

-- The key holds tenant_id too, so a product can only name its own shop's supplier.
CREATE UNIQUE INDEX IF NOT EXISTS idx_suppliers_tenant_id_id
    ON tenant_data.suppliers (tenant_id, id);
ALTER TABLE tenant_data.products DROP CONSTRAINT IF EXISTS products_supplier_tenant_fk;
ALTER TABLE tenant_data.products
    ADD CONSTRAINT products_supplier_tenant_fk FOREIGN KEY (tenant_id, supplier_id)
    REFERENCES tenant_data.suppliers (tenant_id, id) ON DELETE SET NULL (supplier_id);

CREATE INDEX IF NOT EXISTS idx_products_variant_group
    ON tenant_data.products (tenant_id, variant_group) WHERE variant_group IS NOT NULL;

COMMIT;
