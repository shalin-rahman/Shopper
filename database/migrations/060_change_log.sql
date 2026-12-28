-- Change log: more records are logged, and no password or gateway key is ever saved (U12).
-- Safe to rerun. The log stays append-only: no row is updated or deleted here.
BEGIN;

CREATE INDEX IF NOT EXISTS idx_audit_tenant_changed
    ON tenant_data.audit_log (tenant_id, changed_at DESC, id DESC);

-- For staff and shop settings: the secrets are removed before the row is saved. A change of
-- a secret is recorded only as the fact that one changed.
CREATE OR REPLACE FUNCTION tenant_data.audit_private_change_fn()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    secret CONSTANT TEXT := '(password|secret|_key$|^sslcommerz_|^bkash_|^nagad_)';
    v_old JSONB;
    v_new JSONB;
    v_row JSONB;
    v_old_secrets JSONB;
    v_new_secrets JSONB;
    v_actor TEXT;
BEGIN
    v_actor := COALESCE(NULLIF(BTRIM(COALESCE(current_setting('app.changed_by', true), '')), ''), 'system');
    IF TG_OP <> 'INSERT' THEN
        v_old := to_jsonb(OLD);
    END IF;
    IF TG_OP <> 'DELETE' THEN
        v_new := to_jsonb(NEW);
    END IF;
    v_row := COALESCE(v_new, v_old);

    SELECT jsonb_object_agg(key, value) INTO v_old_secrets FROM jsonb_each(v_old) WHERE key ~ secret;
    SELECT jsonb_object_agg(key, value) INTO v_new_secrets FROM jsonb_each(v_new) WHERE key ~ secret;
    v_old := v_old - ARRAY(SELECT key FROM jsonb_object_keys(v_old) AS key WHERE key ~ secret);
    v_new := v_new - ARRAY(SELECT key FROM jsonb_object_keys(v_new) AS key WHERE key ~ secret);
    IF TG_OP = 'UPDATE' AND v_old_secrets IS DISTINCT FROM v_new_secrets THEN
        v_new := v_new || '{"secrets_changed": true}'::jsonb;
    END IF;

    INSERT INTO tenant_data.audit_log (tenant_id, table_name, record_id, action, old_values, new_values, changed_by)
    VALUES (
        (v_row ->> 'tenant_id')::uuid,
        TG_TABLE_SCHEMA || '.' || TG_TABLE_NAME,
        -- Shop settings have no id: the shop's own.
        COALESCE(v_row ->> 'id', v_row ->> 'tenant_id')::uuid,
        TG_OP, v_old, v_new, v_actor
    );
    RETURN NULL;
END;
$$;

GRANT EXECUTE ON FUNCTION tenant_data.audit_private_change_fn() TO shopper_app;

DO $$
DECLARE
    t TEXT;
    fn TEXT;
BEGIN
    FOREACH t IN ARRAY ARRAY[
        'staff', 'customers', 'suppliers', 'branches', 'expenses', 'customer_collections',
        'supplier_payments', 'purchase_orders', 'account_transfers',
        'product_categories', 'expense_categories'
    ] LOOP
        fn := CASE WHEN t = 'staff' THEN 'audit_private_change_fn' ELSE 'audit_row_change_fn' END;
        EXECUTE format('DROP TRIGGER IF EXISTS trg_audit_%1$s ON tenant_data.%1$I', t);
        EXECUTE format(
            'CREATE TRIGGER trg_audit_%1$s AFTER INSERT OR DELETE ON tenant_data.%1$I '
            'FOR EACH ROW EXECUTE FUNCTION tenant_data.%2$I()', t, fn);
        EXECUTE format('DROP TRIGGER IF EXISTS trg_audit_%1$s_update ON tenant_data.%1$I', t);
        -- A change of updated_at alone is not a change.
        EXECUTE format(
            'CREATE TRIGGER trg_audit_%1$s_update AFTER UPDATE ON tenant_data.%1$I FOR EACH ROW '
            'WHEN ((to_jsonb(OLD) - ''updated_at'') IS DISTINCT FROM (to_jsonb(NEW) - ''updated_at'')) '
            'EXECUTE FUNCTION tenant_data.%2$I()', t, fn);
    END LOOP;
END;
$$;

-- An invoice is logged when it is cancelled, or a buyer number already stored is corrected.
DROP TRIGGER IF EXISTS trg_audit_invoices_update ON tenant_data.invoices;
CREATE TRIGGER trg_audit_invoices_update
    AFTER UPDATE ON tenant_data.invoices
    FOR EACH ROW
    WHEN (
        (NEW.status = 'cancelled' AND OLD.status IS DISTINCT FROM NEW.status)
        OR (OLD.buyer_bin IS NOT NULL AND OLD.buyer_bin IS DISTINCT FROM NEW.buyer_bin)
        OR (OLD.buyer_nid IS NOT NULL AND OLD.buyer_nid IS DISTINCT FROM NEW.buyer_nid)
        OR (OLD.buyer_tin IS NOT NULL AND OLD.buyer_tin IS DISTINCT FROM NEW.buyer_tin)
    )
    EXECUTE FUNCTION tenant_data.audit_row_change_fn();

DROP TRIGGER IF EXISTS trg_audit_tenant_settings ON platform.tenant_settings;
CREATE TRIGGER trg_audit_tenant_settings
    AFTER UPDATE ON platform.tenant_settings
    FOR EACH ROW
    WHEN ((to_jsonb(OLD) - 'updated_at') IS DISTINCT FROM (to_jsonb(NEW) - 'updated_at'))
    EXECUTE FUNCTION tenant_data.audit_private_change_fn();

COMMIT;
