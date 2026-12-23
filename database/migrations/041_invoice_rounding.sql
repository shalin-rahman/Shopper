-- database/migrations/041_invoice_rounding.sql
-- Older web invoices have totals with 4 decimals, which a payment in taka and paisa can never
-- clear. What is due is now compared and stored with 2 decimals; the totals stay as issued.
-- invoices.created_by is the staff member who made the sale. Older sales stay empty.
-- Safe to rerun.

BEGIN;

ALTER TABLE tenant_data.invoices ADD COLUMN IF NOT EXISTS created_by UUID;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conrelid = 'tenant_data.invoices'::regclass
          AND conname = 'invoices_created_by_tfk'
    ) THEN
        ALTER TABLE tenant_data.invoices
            ADD CONSTRAINT invoices_created_by_tfk
            FOREIGN KEY (tenant_id, created_by)
            REFERENCES tenant_data.staff (tenant_id, id)
            ON DELETE NO ACTION;
    END IF;
END $$;

-- Same as 031, with the remaining amount rounded.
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

-- Invoices already paid to the last paisa, but left open by the extra decimals.
UPDATE tenant_data.invoices
SET status = 'paid', balance_due = 0, updated_at = now()
WHERE status = 'partially_paid'
  AND ROUND(total_amount - amount_paid, 2) <= 0;

COMMIT;
