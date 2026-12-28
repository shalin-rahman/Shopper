-- Idempotent: safe via database/run_migrations.py.
-- Platform billing (U15) and the date a shop closed (V17).
BEGIN;

ALTER TABLE platform.tenants ADD COLUMN IF NOT EXISTS closed_at TIMESTAMPTZ;

-- Shops closed before this migration: the latest recorded change to a closed status, else now.
UPDATE platform.tenants t
SET closed_at = COALESCE(
    (SELECT max(a.changed_at) FROM tenant_data.audit_log a
      WHERE a.tenant_id = t.id AND a.table_name = 'platform.tenants'
        AND a.new_values ->> 'status' IN ('canceled', 'deleted')),
    now())
WHERE t.status IN ('canceled', 'deleted') AND t.closed_at IS NULL;

-- One active subscription per shop. Its expires_at is "paid until".
UPDATE platform.subscriptions s
SET status = 'inactive', updated_at = now()
WHERE s.status = 'active'
  AND EXISTS (SELECT 1 FROM platform.subscriptions n
               WHERE n.tenant_id = s.tenant_id AND n.status = 'active'
                 AND (n.created_at, n.id) > (s.created_at, s.id));
CREATE UNIQUE INDEX IF NOT EXISTS uq_subscriptions_one_active
    ON platform.subscriptions (tenant_id) WHERE status = 'active';

ALTER TABLE platform.billing_transactions
    ADD COLUMN IF NOT EXISTS shop_code TEXT,
    ADD COLUMN IF NOT EXISTS method TEXT,
    ADD COLUMN IF NOT EXISTS reference TEXT,
    ADD COLUMN IF NOT EXISTS paid_on DATE,
    ADD COLUMN IF NOT EXISTS months INTEGER,
    ADD COLUMN IF NOT EXISTS request_id UUID,
    ADD COLUMN IF NOT EXISTS extends_from TIMESTAMPTZ,
    ADD COLUMN IF NOT EXISTS extends_to TIMESTAMPTZ,
    ADD COLUMN IF NOT EXISTS cancelled_at TIMESTAMPTZ,
    ADD COLUMN IF NOT EXISTS cancel_reason TEXT;
UPDATE platform.billing_transactions b
SET shop_code = t.subdomain
FROM platform.tenants t
WHERE t.id = b.tenant_id AND b.shop_code IS NULL;
CREATE UNIQUE INDEX IF NOT EXISTS uq_billing_transactions_request
    ON platform.billing_transactions (request_id);

-- Money received outlives the shop: the row stays, with the shop code and no shop id.
ALTER TABLE platform.billing_transactions ALTER COLUMN tenant_id DROP NOT NULL;
ALTER TABLE platform.billing_transactions DROP CONSTRAINT IF EXISTS billing_transactions_tenant_id_fkey;
ALTER TABLE platform.billing_transactions
    ADD CONSTRAINT billing_transactions_tenant_id_fkey
    FOREIGN KEY (tenant_id) REFERENCES platform.tenants (id) ON DELETE SET NULL;

COMMIT;
