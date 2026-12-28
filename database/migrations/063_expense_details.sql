-- R7: who an expense was paid to, its bill number and receipt photo, and monthly expense templates.

BEGIN;

ALTER TABLE tenant_data.expenses ADD COLUMN IF NOT EXISTS payee TEXT;
ALTER TABLE tenant_data.expenses ADD COLUMN IF NOT EXISTS reference_no TEXT;
ALTER TABLE tenant_data.expenses ADD COLUMN IF NOT EXISTS template_id UUID;
ALTER TABLE tenant_data.expenses ADD COLUMN IF NOT EXISTS template_month DATE;

CREATE UNIQUE INDEX IF NOT EXISTS uq_expenses_tenant_id ON tenant_data.expenses (tenant_id, id);
CREATE UNIQUE INDEX IF NOT EXISTS uq_expense_categories_tenant_id
    ON tenant_data.expense_categories (tenant_id, id);
-- A template makes one expense a month.
CREATE UNIQUE INDEX IF NOT EXISTS uq_expenses_template_month
    ON tenant_data.expenses (tenant_id, template_id, template_month) WHERE template_id IS NOT NULL;

CREATE TABLE IF NOT EXISTS tenant_data.expense_templates (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id UUID NOT NULL REFERENCES platform.tenants (id) ON DELETE CASCADE,
    category_id UUID NOT NULL,
    amount NUMERIC(18, 4) NOT NULL CHECK (amount > 0),
    payee TEXT,
    method TEXT NOT NULL DEFAULT 'cash'
        CHECK (method IN ('cash', 'bank', 'check', 'bkash', 'nagad', 'rocket', 'card')),
    day_of_month INTEGER NOT NULL CHECK (day_of_month BETWEEN 1 AND 31),
    is_active BOOLEAN NOT NULL DEFAULT true,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (tenant_id, id)
);

CREATE TABLE IF NOT EXISTS tenant_data.expense_receipts (
    expense_id UUID PRIMARY KEY,
    tenant_id UUID NOT NULL REFERENCES platform.tenants (id) ON DELETE CASCADE,
    mime TEXT NOT NULL CHECK (mime IN ('image/jpeg', 'image/png', 'image/webp')),
    data BYTEA NOT NULL CHECK (octet_length(data) <= 307200),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

ALTER TABLE tenant_data.expense_templates ENABLE ROW LEVEL SECURITY;
ALTER TABLE tenant_data.expense_templates FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS tenant_isolation_expense_templates ON tenant_data.expense_templates;
CREATE POLICY tenant_isolation_expense_templates ON tenant_data.expense_templates FOR ALL TO shopper_app
    USING (tenant_id = tenant_data.app_tenant_id());
GRANT SELECT, INSERT, UPDATE ON tenant_data.expense_templates TO shopper_app;

ALTER TABLE tenant_data.expense_receipts ENABLE ROW LEVEL SECURITY;
ALTER TABLE tenant_data.expense_receipts FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS tenant_isolation_expense_receipts ON tenant_data.expense_receipts;
CREATE POLICY tenant_isolation_expense_receipts ON tenant_data.expense_receipts FOR ALL TO shopper_app
    USING (tenant_id = tenant_data.app_tenant_id());
GRANT SELECT, INSERT, UPDATE ON tenant_data.expense_receipts TO shopper_app;

ALTER TABLE tenant_data.expense_templates DROP CONSTRAINT IF EXISTS expense_templates_category_fk;
ALTER TABLE tenant_data.expense_templates ADD CONSTRAINT expense_templates_category_fk
    FOREIGN KEY (tenant_id, category_id) REFERENCES tenant_data.expense_categories (tenant_id, id);
ALTER TABLE tenant_data.expenses DROP CONSTRAINT IF EXISTS expenses_template_fk;
ALTER TABLE tenant_data.expenses ADD CONSTRAINT expenses_template_fk
    FOREIGN KEY (tenant_id, template_id) REFERENCES tenant_data.expense_templates (tenant_id, id);
ALTER TABLE tenant_data.expense_receipts DROP CONSTRAINT IF EXISTS expense_receipts_expense_fk;
ALTER TABLE tenant_data.expense_receipts ADD CONSTRAINT expense_receipts_expense_fk
    FOREIGN KEY (tenant_id, expense_id) REFERENCES tenant_data.expenses (tenant_id, id) ON DELETE CASCADE;

-- Templates are logged like expenses; receipt bytes stay out of the change log.
DROP TRIGGER IF EXISTS trg_audit_expense_templates ON tenant_data.expense_templates;
CREATE TRIGGER trg_audit_expense_templates AFTER INSERT OR DELETE ON tenant_data.expense_templates
    FOR EACH ROW EXECUTE FUNCTION tenant_data.audit_row_change_fn();
DROP TRIGGER IF EXISTS trg_audit_expense_templates_update ON tenant_data.expense_templates;
CREATE TRIGGER trg_audit_expense_templates_update AFTER UPDATE ON tenant_data.expense_templates
    FOR EACH ROW WHEN (to_jsonb(OLD) IS DISTINCT FROM to_jsonb(NEW))
    EXECUTE FUNCTION tenant_data.audit_row_change_fn();

COMMIT;
