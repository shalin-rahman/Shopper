-- Orders from the shop's public page (D52). An order is a request: nothing moves until
-- the shop accepts it, and accepting makes a normal invoice.
-- Additive and safe to rerun.
BEGIN;

ALTER TABLE platform.tenant_settings
    ADD COLUMN IF NOT EXISTS orders_enabled BOOLEAN NOT NULL DEFAULT FALSE,
    ADD COLUMN IF NOT EXISTS delivery_enabled BOOLEAN NOT NULL DEFAULT FALSE,
    ADD COLUMN IF NOT EXISTS delivery_fee NUMERIC(12, 2) NOT NULL DEFAULT 0,
    -- NULL: the shop's standard rate.
    ADD COLUMN IF NOT EXISTS delivery_vat_rate_pct NUMERIC(5, 2);
ALTER TABLE platform.tenant_settings DROP CONSTRAINT IF EXISTS tenant_settings_delivery;
ALTER TABLE platform.tenant_settings ADD CONSTRAINT tenant_settings_delivery
    CHECK (delivery_fee >= 0 AND (delivery_vat_rate_pct IS NULL OR delivery_vat_rate_pct BETWEEN 0 AND 100));

CREATE TABLE IF NOT EXISTS tenant_data.storefront_orders (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id UUID NOT NULL REFERENCES platform.tenants (id) ON DELETE CASCADE,
    request_id UUID NOT NULL,
    customer_name TEXT NOT NULL,
    phone TEXT NOT NULL,
    fulfilment TEXT NOT NULL CHECK (fulfilment IN ('pickup', 'delivery')),
    address TEXT,
    note TEXT,
    -- The lines as the customer saw them, the delivery fee among them, and how their prices read.
    lines JSONB NOT NULL,
    prices_include_vat BOOLEAN NOT NULL,
    total NUMERIC(18, 2) NOT NULL,
    status TEXT NOT NULL DEFAULT 'new' CHECK (status IN ('new', 'accepted', 'rejected')),
    progress TEXT CHECK (progress IN ('preparing', 'ready', 'on_the_way', 'done')),
    invoice_id UUID,
    decided_by UUID,
    decided_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (tenant_id, id),
    UNIQUE (tenant_id, request_id)
);
CREATE INDEX IF NOT EXISTS storefront_orders_list
    ON tenant_data.storefront_orders (tenant_id, status, created_at DESC);

ALTER TABLE tenant_data.storefront_orders DROP CONSTRAINT IF EXISTS storefront_orders_invoice_fk;
ALTER TABLE tenant_data.storefront_orders ADD CONSTRAINT storefront_orders_invoice_fk
    FOREIGN KEY (tenant_id, invoice_id) REFERENCES tenant_data.invoices (tenant_id, id);
ALTER TABLE tenant_data.storefront_orders DROP CONSTRAINT IF EXISTS storefront_orders_staff_fk;
ALTER TABLE tenant_data.storefront_orders ADD CONSTRAINT storefront_orders_staff_fk
    FOREIGN KEY (tenant_id, decided_by) REFERENCES tenant_data.staff (tenant_id, id);

ALTER TABLE tenant_data.storefront_orders ENABLE ROW LEVEL SECURITY;
ALTER TABLE tenant_data.storefront_orders FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS tenant_isolation_storefront_orders ON tenant_data.storefront_orders;
CREATE POLICY tenant_isolation_storefront_orders ON tenant_data.storefront_orders FOR ALL TO shopper_app
    USING (tenant_id = tenant_data.app_tenant_id());
GRANT SELECT, INSERT, UPDATE ON tenant_data.storefront_orders TO shopper_app;

DROP TRIGGER IF EXISTS trg_audit_storefront_orders ON tenant_data.storefront_orders;
CREATE TRIGGER trg_audit_storefront_orders AFTER INSERT OR UPDATE OR DELETE ON tenant_data.storefront_orders
    FOR EACH ROW EXECUTE FUNCTION tenant_data.audit_row_change_fn();

COMMIT;
