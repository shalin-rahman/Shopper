-- Purchases with the supplier's invoice, input VAT and other cost, received in parts (V2).
-- Safe to rerun: the first run alone fills the new columns and writes a receipt for each older order.
BEGIN;

-- A role that row-level security would filter gets an error here, not a false "nothing to fill".
SET LOCAL row_security = off;

-- Shop settings. Only the run that adds the column turns it on for shops with a BIN: later it is the admin's choice.
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = 'platform' AND table_name = 'tenant_settings' AND column_name = 'vat_registered'
    ) THEN
        ALTER TABLE platform.tenant_settings ADD COLUMN IF NOT EXISTS vat_registered BOOLEAN NOT NULL DEFAULT false;
        UPDATE platform.tenant_settings SET vat_registered = true WHERE btrim(COALESCE(bin, '')) <> '';
    END IF;
END $$;
ALTER TABLE platform.tenant_settings
    ADD COLUMN IF NOT EXISTS default_profit_type TEXT NOT NULL DEFAULT 'none',
    ADD COLUMN IF NOT EXISTS default_profit_value NUMERIC(12, 2) NOT NULL DEFAULT 0;
ALTER TABLE platform.tenant_settings DROP CONSTRAINT IF EXISTS tenant_settings_default_profit_check;
ALTER TABLE platform.tenant_settings ADD CONSTRAINT tenant_settings_default_profit_check
    CHECK (default_profit_type IN ('none', 'percent', 'amount') AND default_profit_value >= 0);

-- received_total: what is owed for the goods that arrived, only while the rest is still to come.
-- Owed on an order = COALESCE(received_total, total_amount) once it is received or partially received.
ALTER TABLE tenant_data.purchase_orders ADD COLUMN IF NOT EXISTS received_total NUMERIC(18, 4);
ALTER TABLE tenant_data.purchase_orders DROP CONSTRAINT IF EXISTS purchase_orders_status_check;
ALTER TABLE tenant_data.purchase_orders ADD CONSTRAINT purchase_orders_status_check
    CHECK (status IN ('draft', 'sent', 'partially_received', 'received', 'canceled'));
ALTER TABLE tenant_data.purchase_orders DROP CONSTRAINT IF EXISTS purchase_orders_received_total_check;
ALTER TABLE tenant_data.purchase_orders ADD CONSTRAINT purchase_orders_received_total_check
    CHECK ((status = 'partially_received') = (received_total IS NOT NULL));

ALTER TABLE tenant_data.po_lines ADD COLUMN IF NOT EXISTS received_qty NUMERIC(18, 4) NOT NULL DEFAULT 0;
CREATE UNIQUE INDEX IF NOT EXISTS uq_po_lines_tenant_id_id ON tenant_data.po_lines (tenant_id, id);

-- What the return took off the order. Empty on older notes: their amount before VAT.
ALTER TABLE tenant_data.debit_notes ADD COLUMN IF NOT EXISTS credited NUMERIC(18, 4);

-- One row each time goods of an order arrive.
CREATE TABLE IF NOT EXISTS tenant_data.purchase_receipts (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id UUID NOT NULL REFERENCES platform.tenants (id) ON DELETE CASCADE,
    po_id UUID NOT NULL,
    branch_id UUID,
    supplier_invoice_no TEXT,
    supplier_invoice_date DATE NOT NULL,
    other_cost NUMERIC(18, 4) NOT NULL DEFAULT 0 CHECK (other_cost >= 0),
    -- False: nobody gave the VAT of every line, so a 0 in the VAT register is not a fact.
    vat_entered BOOLEAN NOT NULL DEFAULT false,
    -- False: the shop was not VAT registered, so the VAT is part of the cost of the goods.
    vat_claimed BOOLEAN NOT NULL DEFAULT false,
    request_id UUID,
    created_by UUID,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (tenant_id, id)
);
CREATE UNIQUE INDEX IF NOT EXISTS uq_purchase_receipts_request
    ON tenant_data.purchase_receipts (tenant_id, request_id) WHERE request_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS ix_purchase_receipts_date
    ON tenant_data.purchase_receipts (tenant_id, supplier_invoice_date);
CREATE INDEX IF NOT EXISTS ix_purchase_receipts_po ON tenant_data.purchase_receipts (tenant_id, po_id);

CREATE TABLE IF NOT EXISTS tenant_data.purchase_receipt_lines (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id UUID NOT NULL REFERENCES platform.tenants (id) ON DELETE CASCADE,
    receipt_id UUID NOT NULL,
    po_line_id UUID NOT NULL,
    product_id UUID NOT NULL,
    qty NUMERIC(18, 4) NOT NULL CHECK (qty > 0),
    goods_value NUMERIC(18, 4) NOT NULL,
    vat_rate NUMERIC(5, 2),
    vat_amount NUMERIC(18, 4) NOT NULL DEFAULT 0 CHECK (vat_amount >= 0),
    other_cost NUMERIC(18, 4) NOT NULL DEFAULT 0,
    -- What a unit costs in stock: with its share of other cost, and with VAT that is not claimed.
    unit_cost NUMERIC(18, 4) NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_purchase_receipt_lines_receipt
    ON tenant_data.purchase_receipt_lines (tenant_id, receipt_id);

ALTER TABLE tenant_data.purchase_receipts ENABLE ROW LEVEL SECURITY;
ALTER TABLE tenant_data.purchase_receipts FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS tenant_isolation_purchase_receipts ON tenant_data.purchase_receipts;
CREATE POLICY tenant_isolation_purchase_receipts ON tenant_data.purchase_receipts FOR ALL TO shopper_app
    USING (tenant_id = tenant_data.app_tenant_id());
GRANT SELECT, INSERT ON tenant_data.purchase_receipts TO shopper_app;

ALTER TABLE tenant_data.purchase_receipt_lines ENABLE ROW LEVEL SECURITY;
ALTER TABLE tenant_data.purchase_receipt_lines FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS tenant_isolation_purchase_receipt_lines ON tenant_data.purchase_receipt_lines;
CREATE POLICY tenant_isolation_purchase_receipt_lines ON tenant_data.purchase_receipt_lines FOR ALL TO shopper_app
    USING (tenant_id = tenant_data.app_tenant_id());
GRANT SELECT, INSERT ON tenant_data.purchase_receipt_lines TO shopper_app;

ALTER TABLE tenant_data.purchase_receipts DROP CONSTRAINT IF EXISTS purchase_receipts_po_fk;
ALTER TABLE tenant_data.purchase_receipts ADD CONSTRAINT purchase_receipts_po_fk
    FOREIGN KEY (tenant_id, po_id) REFERENCES tenant_data.purchase_orders (tenant_id, id);
ALTER TABLE tenant_data.purchase_receipts DROP CONSTRAINT IF EXISTS purchase_receipts_branch_fk;
ALTER TABLE tenant_data.purchase_receipts ADD CONSTRAINT purchase_receipts_branch_fk
    FOREIGN KEY (tenant_id, branch_id) REFERENCES tenant_data.branches (tenant_id, id);
ALTER TABLE tenant_data.purchase_receipt_lines DROP CONSTRAINT IF EXISTS purchase_receipt_lines_receipt_fk;
ALTER TABLE tenant_data.purchase_receipt_lines ADD CONSTRAINT purchase_receipt_lines_receipt_fk
    FOREIGN KEY (tenant_id, receipt_id) REFERENCES tenant_data.purchase_receipts (tenant_id, id) ON DELETE CASCADE;
ALTER TABLE tenant_data.purchase_receipt_lines DROP CONSTRAINT IF EXISTS purchase_receipt_lines_po_line_fk;
ALTER TABLE tenant_data.purchase_receipt_lines ADD CONSTRAINT purchase_receipt_lines_po_line_fk
    FOREIGN KEY (tenant_id, po_line_id) REFERENCES tenant_data.po_lines (tenant_id, id);
ALTER TABLE tenant_data.purchase_receipt_lines DROP CONSTRAINT IF EXISTS purchase_receipt_lines_product_fk;
ALTER TABLE tenant_data.purchase_receipt_lines ADD CONSTRAINT purchase_receipt_lines_product_fk
    FOREIGN KEY (tenant_id, product_id) REFERENCES tenant_data.products (tenant_id, id);

-- Orders received before this: everything arrived at once, and nobody entered the VAT.
UPDATE tenant_data.po_lines l
SET received_qty = l.qty
FROM tenant_data.purchase_orders o
WHERE o.id = l.po_id AND o.status = 'received'
  AND NOT EXISTS (SELECT 1 FROM tenant_data.purchase_receipts r WHERE r.po_id = o.id);
WITH older AS (
    INSERT INTO tenant_data.purchase_receipts (tenant_id, po_id, branch_id, supplier_invoice_date, created_at)
    SELECT o.tenant_id, o.id, (
               SELECT st.branch_id FROM tenant_data.stock_transactions st
               WHERE st.reference_type = 'po' AND st.reference_id = o.id ORDER BY st.created_at LIMIT 1
           ), (o.created_at AT TIME ZONE 'Asia/Dhaka')::date, o.created_at
    FROM tenant_data.purchase_orders o
    WHERE o.status = 'received' AND NOT o.is_opening
      AND NOT EXISTS (SELECT 1 FROM tenant_data.purchase_receipts r WHERE r.po_id = o.id)
    RETURNING id, tenant_id, po_id
)
INSERT INTO tenant_data.purchase_receipt_lines (
    tenant_id, receipt_id, po_line_id, product_id, qty, goods_value, unit_cost
)
SELECT r.tenant_id, r.id, l.id, l.product_id, l.qty, l.line_total, l.unit_cost
FROM older r JOIN tenant_data.po_lines l ON l.po_id = r.po_id
WHERE l.qty > 0;

DROP TRIGGER IF EXISTS trg_audit_purchase_receipts ON tenant_data.purchase_receipts;
CREATE TRIGGER trg_audit_purchase_receipts AFTER INSERT OR DELETE ON tenant_data.purchase_receipts
    FOR EACH ROW EXECUTE FUNCTION tenant_data.audit_row_change_fn();

COMMIT;
