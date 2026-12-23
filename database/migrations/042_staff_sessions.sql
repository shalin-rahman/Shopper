-- database/migrations/042_staff_sessions.sql
-- Staff tokens issued before this time are refused. A password reset or a disabled account sets it.
-- Empty means no session has been ended yet. Safe to rerun.

BEGIN;

ALTER TABLE tenant_data.staff ADD COLUMN IF NOT EXISTS sessions_valid_from TIMESTAMPTZ;

COMMIT;
