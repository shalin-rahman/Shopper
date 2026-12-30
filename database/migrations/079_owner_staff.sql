-- 079: the platform owner's staff row is marked, so a former owner's row can be switched off.
-- Safe to run again.
BEGIN;

ALTER TABLE tenant_data.staff
    ADD COLUMN IF NOT EXISTS is_platform_owner BOOLEAN NOT NULL DEFAULT false;

-- Before this, only the full name told the owner's rows apart, and a shop could have typed it.
-- The owner's sign-in makes its row with no staff member signed in, so the change log says 'system'.
UPDATE tenant_data.staff s SET is_platform_owner = true
WHERE s.full_name = 'Platform Super User'
  AND NOT s.is_platform_owner
  AND NOT EXISTS (
      SELECT 1 FROM tenant_data.audit_log a
      WHERE a.tenant_id = s.tenant_id AND a.table_name = 'tenant_data.staff'
        AND a.record_id = s.id AND a.action = 'INSERT' AND a.changed_by <> 'system'
  );

COMMIT;
