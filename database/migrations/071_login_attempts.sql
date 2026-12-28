-- 071: sign-in tries, so that a wrong password can be tried only a few times (V9).
-- `account` is a hash of the name: people type passwords and phone numbers there by mistake.
-- `tenant_id` NULL is the platform admin's account. Rows live about two hours.
BEGIN;

CREATE TABLE IF NOT EXISTS platform.login_attempts (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    tenant_id UUID REFERENCES platform.tenants (id) ON DELETE CASCADE,
    account TEXT NOT NULL,
    address TEXT NOT NULL,
    at TIMESTAMPTZ NOT NULL,
    locks_address BOOLEAN NOT NULL DEFAULT false,
    locks_account BOOLEAN NOT NULL DEFAULT false
);

CREATE INDEX IF NOT EXISTS idx_login_attempts_account ON platform.login_attempts (account, tenant_id);
CREATE INDEX IF NOT EXISTS idx_login_attempts_at ON platform.login_attempts (at);

GRANT SELECT, INSERT, UPDATE, DELETE ON platform.login_attempts TO shopper_app;
GRANT ALL ON platform.login_attempts TO shopper_migrate;

COMMIT;
