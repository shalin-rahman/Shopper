-- Limits on shop registration, and the 'refused' status for a registration that is turned down.

BEGIN;

CREATE TABLE IF NOT EXISTS platform.registration_tries (
    id      BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    address TEXT NOT NULL,
    at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    created BOOLEAN NOT NULL DEFAULT true
);
CREATE INDEX IF NOT EXISTS registration_tries_address_idx ON platform.registration_tries (address, at);
CREATE INDEX IF NOT EXISTS registration_tries_at_idx ON platform.registration_tries (at);

GRANT SELECT, INSERT, UPDATE, DELETE ON platform.registration_tries TO shopper_migrate;

ALTER TABLE platform.tenants DROP CONSTRAINT IF EXISTS tenants_status_check;
ALTER TABLE platform.tenants ADD CONSTRAINT tenants_status_check
    CHECK (status IN ('trialing','active','past_due','suspended','canceled','deleted','pending','refused'));

COMMIT;
