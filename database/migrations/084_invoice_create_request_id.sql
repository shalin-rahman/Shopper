-- A draft remembers the request that made it, so a retry does not make a second one.
BEGIN;

ALTER TABLE tenant_data.invoices ADD COLUMN IF NOT EXISTS create_request_id UUID;

CREATE UNIQUE INDEX IF NOT EXISTS invoices_create_request_id_key
    ON tenant_data.invoices (tenant_id, create_request_id)
    WHERE create_request_id IS NOT NULL;

COMMIT;
