-- 036: one row per deleted shop; it outlives the shop's own rows.
BEGIN;

CREATE TABLE IF NOT EXISTS platform.tenant_deletions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id UUID NOT NULL,
    subdomain TEXT NOT NULL,
    status TEXT NOT NULL,
    deleted_by TEXT NOT NULL,
    deleted_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_tenant_deletions_deleted_at
    ON platform.tenant_deletions (deleted_at);

GRANT SELECT, INSERT ON platform.tenant_deletions TO shopper_migrate;

COMMIT;
