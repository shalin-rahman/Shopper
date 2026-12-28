-- database/migrations/059_stock_counts.sql
-- Stock counts. A count starts with the stock of one branch (snapshot_qty). Each counted line keeps the
-- stock at the moment it was entered (expected_qty), so what moved before and after is allowed for.
-- Approval writes the differences as stock movements with reason 'count'.
-- Safe to rerun.

BEGIN;

CREATE TABLE IF NOT EXISTS tenant_data.stock_counts (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id UUID NOT NULL REFERENCES platform.tenants (id) ON DELETE CASCADE,
    branch_id UUID NOT NULL,
    status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'approved', 'cancelled')),
    note TEXT,
    created_by UUID,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    closed_by UUID,
    closed_at TIMESTAMPTZ,
    UNIQUE (tenant_id, id)
);
CREATE UNIQUE INDEX IF NOT EXISTS uq_stock_counts_open
    ON tenant_data.stock_counts (tenant_id, branch_id) WHERE status = 'open';

CREATE TABLE IF NOT EXISTS tenant_data.stock_count_lines (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id UUID NOT NULL REFERENCES platform.tenants (id) ON DELETE CASCADE,
    count_id UUID NOT NULL,
    product_id UUID NOT NULL,
    snapshot_qty NUMERIC(18, 4) NOT NULL,
    expected_qty NUMERIC(18, 4),
    counted_qty NUMERIC(18, 4) CHECK (counted_qty >= 0),
    UNIQUE (count_id, product_id)
);

ALTER TABLE tenant_data.stock_counts ENABLE ROW LEVEL SECURITY;
ALTER TABLE tenant_data.stock_counts FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS tenant_isolation_stock_counts ON tenant_data.stock_counts;
CREATE POLICY tenant_isolation_stock_counts ON tenant_data.stock_counts FOR ALL TO shopper_app
    USING (tenant_id = tenant_data.app_tenant_id());
GRANT SELECT, INSERT, UPDATE ON tenant_data.stock_counts TO shopper_app;

ALTER TABLE tenant_data.stock_count_lines ENABLE ROW LEVEL SECURITY;
ALTER TABLE tenant_data.stock_count_lines FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS tenant_isolation_stock_count_lines ON tenant_data.stock_count_lines;
CREATE POLICY tenant_isolation_stock_count_lines ON tenant_data.stock_count_lines FOR ALL TO shopper_app
    USING (tenant_id = tenant_data.app_tenant_id());
GRANT SELECT, INSERT, UPDATE ON tenant_data.stock_count_lines TO shopper_app;

ALTER TABLE tenant_data.stock_counts DROP CONSTRAINT IF EXISTS stock_counts_branch_fk;
ALTER TABLE tenant_data.stock_counts ADD CONSTRAINT stock_counts_branch_fk
    FOREIGN KEY (tenant_id, branch_id) REFERENCES tenant_data.branches (tenant_id, id);
ALTER TABLE tenant_data.stock_count_lines DROP CONSTRAINT IF EXISTS stock_count_lines_count_fk;
ALTER TABLE tenant_data.stock_count_lines ADD CONSTRAINT stock_count_lines_count_fk
    FOREIGN KEY (tenant_id, count_id) REFERENCES tenant_data.stock_counts (tenant_id, id) ON DELETE CASCADE;
ALTER TABLE tenant_data.stock_count_lines DROP CONSTRAINT IF EXISTS stock_count_lines_product_fk;
ALTER TABLE tenant_data.stock_count_lines ADD CONSTRAINT stock_count_lines_product_fk
    FOREIGN KEY (tenant_id, product_id) REFERENCES tenant_data.products (tenant_id, id);

COMMIT;
