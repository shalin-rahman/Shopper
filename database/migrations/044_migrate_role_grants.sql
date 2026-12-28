-- database/migrations/044_migrate_role_grants.sql
-- shopper_migrate registers, exports and deletes shops, but 12 tenant tables (staff, suppliers,
-- expenses and others) were never granted to it, so registering a shop failed with "permission
-- denied for table staff" unless the API used a superuser. Tables made later are covered too.
-- platform.tenant_deletions stays insert-only on purpose.
-- Safe to rerun.

BEGIN;

GRANT ALL ON ALL TABLES IN SCHEMA tenant_data TO shopper_migrate;

ALTER DEFAULT PRIVILEGES IN SCHEMA tenant_data
    GRANT ALL ON TABLES TO shopper_migrate;

COMMIT;
