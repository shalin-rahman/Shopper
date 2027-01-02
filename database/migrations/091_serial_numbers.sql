-- IMEI and serial numbers (D55): one row for each numbered piece, and what happened to it.
BEGIN;

ALTER TABLE tenant_data.products ADD COLUMN IF NOT EXISTS has_serials BOOLEAN NOT NULL DEFAULT false;

-- The numbers printed on the bill. They stay there after a return. serials_missing counts the pieces
-- sold without one (an order from the web shop, or a till that did not ask).
ALTER TABLE tenant_data.invoice_lines ADD COLUMN IF NOT EXISTS serials TEXT[];
ALTER TABLE tenant_data.invoice_lines ADD COLUMN IF NOT EXISTS serials_missing INT NOT NULL DEFAULT 0;
CREATE INDEX IF NOT EXISTS invoice_lines_serials_missing ON tenant_data.invoice_lines (tenant_id, product_id)
    WHERE serials_missing > 0;

CREATE TABLE IF NOT EXISTS tenant_data.serial_numbers (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id UUID NOT NULL REFERENCES platform.tenants (id) ON DELETE CASCADE,
    product_id UUID NOT NULL,
    -- Upper case without spaces (services/serials.py), so that a scan and a typed number are the same.
    serial_no TEXT NOT NULL CHECK (serial_no <> '' AND length(serial_no) <= 60),
    status TEXT NOT NULL CHECK (status IN ('in_stock', 'sold', 'gone')),
    branch_id UUID NOT NULL,
    -- The sale line that holds it now.
    invoice_line_id UUID,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK ((status = 'sold') = (invoice_line_id IS NOT NULL)),
    UNIQUE (tenant_id, product_id, serial_no),
    UNIQUE (tenant_id, id)
);
-- One number is in stock once in a shop, whatever the product.
CREATE UNIQUE INDEX IF NOT EXISTS serial_numbers_in_stock_once ON tenant_data.serial_numbers (tenant_id, serial_no)
    WHERE status = 'in_stock';
CREATE INDEX IF NOT EXISTS serial_numbers_stock ON tenant_data.serial_numbers (tenant_id, product_id, branch_id)
    WHERE status = 'in_stock';
CREATE INDEX IF NOT EXISTS serial_numbers_line ON tenant_data.serial_numbers (tenant_id, invoice_line_id)
    WHERE invoice_line_id IS NOT NULL;

CREATE TABLE IF NOT EXISTS tenant_data.serial_events (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id UUID NOT NULL REFERENCES platform.tenants (id) ON DELETE CASCADE,
    serial_id UUID NOT NULL,
    kind TEXT NOT NULL CHECK (kind IN ('added', 'received', 'sold', 'returned', 'sale_cancelled', 'moved_out',
        'moved_in', 'sent_back', 'written_off', 'undone', 'taken_off', 'renamed', 'refused')),
    branch_id UUID,
    stock_transaction_id UUID,
    invoice_line_id UUID,
    note TEXT,
    at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    UNIQUE (tenant_id, id)
);
CREATE INDEX IF NOT EXISTS serial_events_history ON tenant_data.serial_events (tenant_id, serial_id, at);
CREATE INDEX IF NOT EXISTS serial_events_movement ON tenant_data.serial_events (tenant_id, stock_transaction_id);

ALTER TABLE tenant_data.serial_numbers DROP CONSTRAINT IF EXISTS serial_numbers_product_fk;
ALTER TABLE tenant_data.serial_numbers ADD CONSTRAINT serial_numbers_product_fk
    FOREIGN KEY (tenant_id, product_id) REFERENCES tenant_data.products (tenant_id, id);
ALTER TABLE tenant_data.serial_numbers DROP CONSTRAINT IF EXISTS serial_numbers_branch_fk;
ALTER TABLE tenant_data.serial_numbers ADD CONSTRAINT serial_numbers_branch_fk
    FOREIGN KEY (tenant_id, branch_id) REFERENCES tenant_data.branches (tenant_id, id);
ALTER TABLE tenant_data.serial_numbers DROP CONSTRAINT IF EXISTS serial_numbers_line_fk;
ALTER TABLE tenant_data.serial_numbers ADD CONSTRAINT serial_numbers_line_fk
    FOREIGN KEY (tenant_id, invoice_line_id) REFERENCES tenant_data.invoice_lines (tenant_id, id);
ALTER TABLE tenant_data.serial_events DROP CONSTRAINT IF EXISTS serial_events_serial_fk;
ALTER TABLE tenant_data.serial_events ADD CONSTRAINT serial_events_serial_fk
    FOREIGN KEY (tenant_id, serial_id) REFERENCES tenant_data.serial_numbers (tenant_id, id);
ALTER TABLE tenant_data.serial_events DROP CONSTRAINT IF EXISTS serial_events_branch_fk;
ALTER TABLE tenant_data.serial_events ADD CONSTRAINT serial_events_branch_fk
    FOREIGN KEY (tenant_id, branch_id) REFERENCES tenant_data.branches (tenant_id, id);
ALTER TABLE tenant_data.serial_events DROP CONSTRAINT IF EXISTS serial_events_movement_fk;
ALTER TABLE tenant_data.serial_events ADD CONSTRAINT serial_events_movement_fk
    FOREIGN KEY (tenant_id, stock_transaction_id) REFERENCES tenant_data.stock_transactions (tenant_id, id);
ALTER TABLE tenant_data.serial_events DROP CONSTRAINT IF EXISTS serial_events_line_fk;
ALTER TABLE tenant_data.serial_events ADD CONSTRAINT serial_events_line_fk
    FOREIGN KEY (tenant_id, invoice_line_id) REFERENCES tenant_data.invoice_lines (tenant_id, id);

ALTER TABLE tenant_data.serial_numbers ENABLE ROW LEVEL SECURITY;
ALTER TABLE tenant_data.serial_numbers FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS tenant_isolation_serial_numbers ON tenant_data.serial_numbers;
CREATE POLICY tenant_isolation_serial_numbers ON tenant_data.serial_numbers FOR ALL TO shopper_app
    USING (tenant_id = tenant_data.app_tenant_id());
GRANT SELECT, INSERT, UPDATE ON tenant_data.serial_numbers TO shopper_app;

-- History is only added to.
ALTER TABLE tenant_data.serial_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE tenant_data.serial_events FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS tenant_isolation_serial_events ON tenant_data.serial_events;
CREATE POLICY tenant_isolation_serial_events ON tenant_data.serial_events FOR ALL TO shopper_app
    USING (tenant_id = tenant_data.app_tenant_id());
GRANT SELECT, INSERT ON tenant_data.serial_events TO shopper_app;

DROP TRIGGER IF EXISTS trg_audit_serial_numbers ON tenant_data.serial_numbers;
CREATE TRIGGER trg_audit_serial_numbers AFTER INSERT OR UPDATE OR DELETE ON tenant_data.serial_numbers
    FOR EACH ROW EXECUTE FUNCTION tenant_data.audit_row_change_fn();

COMMIT;
