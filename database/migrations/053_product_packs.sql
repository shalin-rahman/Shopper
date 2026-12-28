-- database/migrations/053_product_packs.sql
-- Buying by box and selling by piece. A pack is a named number of base units of one product, with its
-- own price and barcode if the shop wants. Stock, cost layers and movements stay in the base unit.
-- A line that was bought or sold by pack keeps the pack, how many, and the factor of that day: qty is
-- pack_qty * pack_factor. invoice_counters gives each shop its own running invoice number per day.
-- Safe to rerun.

BEGIN;

CREATE TABLE IF NOT EXISTS tenant_data.product_packs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id UUID NOT NULL REFERENCES platform.tenants (id) ON DELETE CASCADE,
    product_id UUID NOT NULL,
    name_en TEXT NOT NULL,
    name_bn TEXT NOT NULL,
    factor NUMERIC(18, 4) NOT NULL CHECK (factor > 1),
    -- Empty: the factor times the product's price.
    sell_price NUMERIC(18, 4) CHECK (sell_price > 0),
    barcode TEXT,
    is_active BOOLEAN NOT NULL DEFAULT true,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

ALTER TABLE tenant_data.product_packs
    DROP CONSTRAINT IF EXISTS product_packs_product_id_tfk;
ALTER TABLE tenant_data.product_packs
    ADD CONSTRAINT product_packs_product_id_tfk
    FOREIGN KEY (tenant_id, product_id)
    REFERENCES tenant_data.products (tenant_id, id) ON DELETE CASCADE;

-- A line names its pack through these three, so it can only name a pack of its own product.
CREATE UNIQUE INDEX IF NOT EXISTS uq_product_packs_tenant_product_id
    ON tenant_data.product_packs (tenant_id, product_id, id);
-- A pack that is switched off gives its name and barcode free for the one that replaces it.
CREATE UNIQUE INDEX IF NOT EXISTS uq_product_packs_name
    ON tenant_data.product_packs (tenant_id, product_id, lower(name_en)) WHERE is_active;
CREATE UNIQUE INDEX IF NOT EXISTS uq_product_packs_barcode
    ON tenant_data.product_packs (tenant_id, barcode) WHERE is_active AND barcode IS NOT NULL;

ALTER TABLE tenant_data.product_packs ENABLE ROW LEVEL SECURITY;
ALTER TABLE tenant_data.product_packs FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS tenant_isolation_product_packs ON tenant_data.product_packs;
CREATE POLICY tenant_isolation_product_packs
    ON tenant_data.product_packs
    FOR ALL
    TO shopper_app
    USING (tenant_id = tenant_data.app_tenant_id())
    WITH CHECK (tenant_id = tenant_data.app_tenant_id());
-- No DELETE: a pack is switched off, because old papers name it.
GRANT SELECT, INSERT, UPDATE ON tenant_data.product_packs TO shopper_app;
GRANT ALL ON tenant_data.product_packs TO shopper_migrate;

DROP TRIGGER IF EXISTS trg_audit_product_packs ON tenant_data.product_packs;
CREATE TRIGGER trg_audit_product_packs
    AFTER INSERT OR UPDATE OR DELETE ON tenant_data.product_packs
    FOR EACH ROW EXECUTE PROCEDURE tenant_data.audit_row_change_fn();

ALTER TABLE tenant_data.po_lines
    ADD COLUMN IF NOT EXISTS pack_id UUID,
    ADD COLUMN IF NOT EXISTS pack_qty NUMERIC(18, 4),
    ADD COLUMN IF NOT EXISTS pack_factor NUMERIC(18, 4);
ALTER TABLE tenant_data.po_lines
    DROP CONSTRAINT IF EXISTS po_lines_pack_check;
ALTER TABLE tenant_data.po_lines
    ADD CONSTRAINT po_lines_pack_check CHECK (
        num_nulls(pack_id, pack_qty, pack_factor) = 3
        OR (num_nulls(pack_id, pack_qty, pack_factor) = 0 AND pack_qty > 0 AND pack_factor > 1
            AND qty = pack_qty * pack_factor)
    );
ALTER TABLE tenant_data.po_lines
    DROP CONSTRAINT IF EXISTS po_lines_pack_id_tfk;
ALTER TABLE tenant_data.po_lines
    ADD CONSTRAINT po_lines_pack_id_tfk
    FOREIGN KEY (tenant_id, product_id, pack_id)
    REFERENCES tenant_data.product_packs (tenant_id, product_id, id) ON DELETE NO ACTION;

ALTER TABLE tenant_data.invoice_lines
    ADD COLUMN IF NOT EXISTS pack_id UUID,
    ADD COLUMN IF NOT EXISTS pack_qty NUMERIC(18, 4),
    ADD COLUMN IF NOT EXISTS pack_factor NUMERIC(18, 4);
ALTER TABLE tenant_data.invoice_lines
    DROP CONSTRAINT IF EXISTS invoice_lines_pack_check;
ALTER TABLE tenant_data.invoice_lines
    ADD CONSTRAINT invoice_lines_pack_check CHECK (
        num_nulls(pack_id, pack_qty, pack_factor) = 3
        OR (num_nulls(pack_id, pack_qty, pack_factor) = 0 AND pack_qty > 0 AND pack_factor > 1
            AND qty = pack_qty * pack_factor)
    );
ALTER TABLE tenant_data.invoice_lines
    DROP CONSTRAINT IF EXISTS invoice_lines_pack_id_tfk;
ALTER TABLE tenant_data.invoice_lines
    ADD CONSTRAINT invoice_lines_pack_id_tfk
    FOREIGN KEY (tenant_id, product_id, pack_id)
    REFERENCES tenant_data.product_packs (tenant_id, product_id, id) ON DELETE NO ACTION;

-- Whether a pack was ever used, which fixes its name and factor.
CREATE INDEX IF NOT EXISTS idx_po_lines_pack
    ON tenant_data.po_lines (tenant_id, pack_id) WHERE pack_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_invoice_lines_pack
    ON tenant_data.invoice_lines (tenant_id, pack_id) WHERE pack_id IS NOT NULL;

CREATE TABLE IF NOT EXISTS tenant_data.invoice_counters (
    tenant_id UUID NOT NULL REFERENCES platform.tenants (id) ON DELETE CASCADE,
    day DATE NOT NULL,
    last_no INT NOT NULL,
    PRIMARY KEY (tenant_id, day)
);

ALTER TABLE tenant_data.invoice_counters ENABLE ROW LEVEL SECURITY;
ALTER TABLE tenant_data.invoice_counters FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS tenant_isolation_invoice_counters ON tenant_data.invoice_counters;
CREATE POLICY tenant_isolation_invoice_counters
    ON tenant_data.invoice_counters
    FOR ALL
    TO shopper_app
    USING (tenant_id = tenant_data.app_tenant_id())
    WITH CHECK (tenant_id = tenant_data.app_tenant_id());
GRANT SELECT, INSERT, UPDATE ON tenant_data.invoice_counters TO shopper_app;
GRANT ALL ON tenant_data.invoice_counters TO shopper_migrate;

COMMIT;
