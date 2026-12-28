-- R8: a shop's bank accounts, each with its own ledger account (the first is 1001, then 1011 on).

BEGIN;

CREATE TABLE IF NOT EXISTS tenant_data.bank_accounts (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id UUID NOT NULL REFERENCES platform.tenants (id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    bank_name TEXT,
    account_no TEXT,
    account_code TEXT NOT NULL,
    is_default BOOLEAN NOT NULL DEFAULT false,
    is_active BOOLEAN NOT NULL DEFAULT true,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK (is_active OR NOT is_default),
    UNIQUE (tenant_id, account_code)
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_bank_accounts_default
    ON tenant_data.bank_accounts (tenant_id) WHERE is_default;

ALTER TABLE tenant_data.bank_accounts ENABLE ROW LEVEL SECURITY;
ALTER TABLE tenant_data.bank_accounts FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS tenant_isolation_bank_accounts ON tenant_data.bank_accounts;
CREATE POLICY tenant_isolation_bank_accounts ON tenant_data.bank_accounts FOR ALL TO shopper_app
    USING (tenant_id = tenant_data.app_tenant_id());
GRANT SELECT, INSERT, UPDATE ON tenant_data.bank_accounts TO shopper_app;

ALTER TABLE tenant_data.bank_accounts DROP CONSTRAINT IF EXISTS bank_accounts_account_fk;
ALTER TABLE tenant_data.bank_accounts ADD CONSTRAINT bank_accounts_account_fk
    FOREIGN KEY (tenant_id, account_code) REFERENCES tenant_data.accounts (tenant_id, code);

DROP TRIGGER IF EXISTS trg_audit_bank_accounts ON tenant_data.bank_accounts;
CREATE TRIGGER trg_audit_bank_accounts AFTER INSERT OR DELETE ON tenant_data.bank_accounts
    FOR EACH ROW EXECUTE FUNCTION tenant_data.audit_row_change_fn();
DROP TRIGGER IF EXISTS trg_audit_bank_accounts_update ON tenant_data.bank_accounts;
CREATE TRIGGER trg_audit_bank_accounts_update AFTER UPDATE ON tenant_data.bank_accounts
    FOR EACH ROW WHEN (to_jsonb(OLD) IS DISTINCT FROM to_jsonb(NEW))
    EXECUTE FUNCTION tenant_data.audit_row_change_fn();

COMMIT;
