-- Long lists (V23): two indexes the measurements asked for, and updated_at that can be trusted,
-- so a till can ask only for what changed since its last sync.

BEGIN;

ALTER TABLE tenant_data.product_categories ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ NOT NULL DEFAULT now();

CREATE OR REPLACE FUNCTION tenant_data.touch_updated_at()
RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    NEW.updated_at := now();
    RETURN NEW;
END $$;

-- Not for a change of stock alone: it would add an audit row (031). The till reads stock_levels.updated_at.
DROP TRIGGER IF EXISTS trg_touch_products ON tenant_data.products;
CREATE TRIGGER trg_touch_products BEFORE UPDATE ON tenant_data.products FOR EACH ROW
    WHEN ((to_jsonb(OLD) - 'stock_quantity') IS DISTINCT FROM (to_jsonb(NEW) - 'stock_quantity'))
    EXECUTE FUNCTION tenant_data.touch_updated_at();

DROP TRIGGER IF EXISTS trg_touch_product_categories ON tenant_data.product_categories;
CREATE TRIGGER trg_touch_product_categories BEFORE UPDATE ON tenant_data.product_categories
    FOR EACH ROW EXECUTE FUNCTION tenant_data.touch_updated_at();
DROP TRIGGER IF EXISTS trg_touch_product_packs ON tenant_data.product_packs;
CREATE TRIGGER trg_touch_product_packs BEFORE UPDATE ON tenant_data.product_packs
    FOR EACH ROW EXECUTE FUNCTION tenant_data.touch_updated_at();
DROP TRIGGER IF EXISTS trg_touch_stock_levels ON tenant_data.stock_levels;
CREATE TRIGGER trg_touch_stock_levels BEFORE UPDATE ON tenant_data.stock_levels
    FOR EACH ROW EXECUTE FUNCTION tenant_data.touch_updated_at();
DROP TRIGGER IF EXISTS trg_touch_customers ON tenant_data.customers;
CREATE TRIGGER trg_touch_customers BEFORE UPDATE ON tenant_data.customers
    FOR EACH ROW EXECUTE FUNCTION tenant_data.touch_updated_at();
DROP TRIGGER IF EXISTS trg_touch_invoices ON tenant_data.invoices;
CREATE TRIGGER trg_touch_invoices BEFORE UPDATE ON tenant_data.invoices
    FOR EACH ROW EXECUTE FUNCTION tenant_data.touch_updated_at();

CREATE INDEX IF NOT EXISTS idx_po_lines_order ON tenant_data.po_lines (tenant_id, po_id);
CREATE INDEX IF NOT EXISTS idx_invoices_newest ON tenant_data.invoices (tenant_id, created_at DESC, id DESC);

COMMIT;
