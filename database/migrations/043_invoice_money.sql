-- database/migrations/043_invoice_money.sql
-- Money taken or given back at the counter on an invoice. Settlements gain two sources: 'counter'
-- (a payment on the invoice) and 'collection' (a customer collection tied to it). Collections keep
-- the client's request id, so a retry is not a second collection. invoice_refunds holds money handed
-- back after a return and lowers the invoice's paid amount.
-- Safe to rerun.

BEGIN;

CREATE UNIQUE INDEX IF NOT EXISTS uq_customer_collections_tenant_id_id
    ON tenant_data.customer_collections (tenant_id, id);

ALTER TABLE tenant_data.customer_collections
    ADD COLUMN IF NOT EXISTS request_id UUID;
CREATE UNIQUE INDEX IF NOT EXISTS uq_customer_collections_request
    ON tenant_data.customer_collections (tenant_id, request_id)
    WHERE request_id IS NOT NULL;

ALTER TABLE tenant_data.customer_collections
    DROP CONSTRAINT IF EXISTS customer_collections_payment_method_check;
ALTER TABLE tenant_data.customer_collections
    ADD CONSTRAINT customer_collections_payment_method_check
    CHECK (payment_method IN ('cash', 'bkash', 'nagad', 'rocket', 'bank', 'card'));

ALTER TABLE tenant_data.invoice_settlements
    ADD COLUMN IF NOT EXISTS collection_id UUID,
    ADD COLUMN IF NOT EXISTS received_by UUID,
    ADD COLUMN IF NOT EXISTS reference_no TEXT;

ALTER TABLE tenant_data.invoice_settlements
    DROP CONSTRAINT IF EXISTS invoice_settlements_source_check;
ALTER TABLE tenant_data.invoice_settlements
    ADD CONSTRAINT invoice_settlements_source_check
    CHECK (source IN ('pos', 'legacy_backfill', 'counter', 'collection'));

ALTER TABLE tenant_data.invoice_settlements
    DROP CONSTRAINT IF EXISTS invoice_settlements_collection_id_tfk;
ALTER TABLE tenant_data.invoice_settlements
    ADD CONSTRAINT invoice_settlements_collection_id_tfk
    FOREIGN KEY (tenant_id, collection_id)
    REFERENCES tenant_data.customer_collections (tenant_id, id) ON DELETE NO ACTION;

ALTER TABLE tenant_data.invoice_settlements
    DROP CONSTRAINT IF EXISTS invoice_settlements_received_by_tfk;
ALTER TABLE tenant_data.invoice_settlements
    ADD CONSTRAINT invoice_settlements_received_by_tfk
    FOREIGN KEY (tenant_id, received_by)
    REFERENCES tenant_data.staff (tenant_id, id) ON DELETE NO ACTION;

CREATE INDEX IF NOT EXISTS idx_invoice_settlements_collection
    ON tenant_data.invoice_settlements (collection_id)
    WHERE collection_id IS NOT NULL;

CREATE TABLE IF NOT EXISTS tenant_data.invoice_refunds (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id UUID NOT NULL REFERENCES platform.tenants (id) ON DELETE CASCADE,
    invoice_id UUID NOT NULL,
    credit_note_id UUID,
    amount NUMERIC(18, 4) NOT NULL CHECK (amount > 0),
    payment_method TEXT NOT NULL
        CHECK (payment_method IN ('cash', 'bkash', 'nagad', 'rocket', 'bank', 'card')),
    reference_no TEXT,
    note TEXT,
    request_id UUID NOT NULL,
    created_by UUID,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (tenant_id, request_id),
    CONSTRAINT invoice_refunds_invoice_id_tfk FOREIGN KEY (tenant_id, invoice_id)
        REFERENCES tenant_data.invoices (tenant_id, id) ON DELETE NO ACTION,
    CONSTRAINT invoice_refunds_credit_note_id_tfk FOREIGN KEY (tenant_id, credit_note_id)
        REFERENCES tenant_data.credit_notes (tenant_id, id) ON DELETE NO ACTION,
    CONSTRAINT invoice_refunds_created_by_tfk FOREIGN KEY (tenant_id, created_by)
        REFERENCES tenant_data.staff (tenant_id, id) ON DELETE NO ACTION
);

CREATE INDEX IF NOT EXISTS idx_invoice_refunds_invoice ON tenant_data.invoice_refunds (invoice_id);

ALTER TABLE tenant_data.invoice_refunds ENABLE ROW LEVEL SECURITY;
ALTER TABLE tenant_data.invoice_refunds FORCE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS tenant_isolation_invoice_refunds ON tenant_data.invoice_refunds;
CREATE POLICY tenant_isolation_invoice_refunds
    ON tenant_data.invoice_refunds
    FOR ALL
    TO shopper_app
    USING (tenant_id = tenant_data.app_tenant_id())
    WITH CHECK (tenant_id = tenant_data.app_tenant_id());

GRANT SELECT, INSERT ON tenant_data.invoice_refunds TO shopper_app;
GRANT ALL ON tenant_data.invoice_refunds TO shopper_migrate;

DROP TRIGGER IF EXISTS trg_audit_invoice_refunds ON tenant_data.invoice_refunds;
CREATE TRIGGER trg_audit_invoice_refunds
    AFTER INSERT OR UPDATE OR DELETE ON tenant_data.invoice_refunds
    FOR EACH ROW EXECUTE PROCEDURE tenant_data.audit_row_change_fn();

-- Same as 041, less the counter refunds. services/payment_settlement.py repeats this sum.
CREATE OR REPLACE FUNCTION tenant_data.refresh_invoice_balance(p_invoice_id UUID)
RETURNS void AS $$
DECLARE
    v_paid NUMERIC;
BEGIN
    SELECT
        COALESCE((
            SELECT SUM(amount)
            FROM tenant_data.payments
            WHERE invoice_id = p_invoice_id
              AND status = 'completed'
        ), 0)
        +
        COALESCE((
            SELECT SUM(amount)
            FROM tenant_data.invoice_settlements
            WHERE invoice_id = p_invoice_id
              AND status = 'completed'
        ), 0)
        -
        COALESCE((
            SELECT SUM(r.amount)
            FROM tenant_data.payment_refunds r
            JOIN tenant_data.payments p ON p.id = r.payment_id
            WHERE r.invoice_id = p_invoice_id
              AND p.status = 'completed'
        ), 0)
        -
        COALESCE((
            SELECT SUM(amount)
            FROM tenant_data.invoice_refunds
            WHERE invoice_id = p_invoice_id
        ), 0)
    INTO v_paid;

    UPDATE tenant_data.invoices
    SET amount_paid = v_paid,
        balance_due = GREATEST(ROUND(total_amount - v_paid, 2), 0),
        status = CASE
            WHEN status = 'cancelled' THEN 'cancelled'
            WHEN ROUND(total_amount - v_paid, 2) <= 0 THEN 'paid'
            WHEN v_paid > 0 THEN 'partially_paid'
            WHEN status = 'draft' THEN 'draft'
            ELSE 'issued'
        END,
        updated_at = now()
    WHERE id = p_invoice_id;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_recalculate_invoice_counter_refund_balance ON tenant_data.invoice_refunds;
CREATE TRIGGER trg_recalculate_invoice_counter_refund_balance
    AFTER INSERT OR UPDATE OR DELETE
    ON tenant_data.invoice_refunds
    FOR EACH ROW
    EXECUTE FUNCTION tenant_data.recalculate_invoice_balance();

COMMIT;
