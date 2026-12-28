-- 040: batch number and expiry date on each delivery (cost layer).
-- Stock leaves earliest expiry first; goods without a date still leave oldest first.
-- The function is 033's with only the ORDER BY changed. Safe to rerun.
BEGIN;

ALTER TABLE tenant_data.cost_layers
    ADD COLUMN IF NOT EXISTS batch_no TEXT,
    ADD COLUMN IF NOT EXISTS expiry_date DATE;

CREATE INDEX IF NOT EXISTS idx_cost_layers_expiry
    ON tenant_data.cost_layers (tenant_id, expiry_date)
    WHERE quantity_remaining > 0 AND expiry_date IS NOT NULL;

CREATE OR REPLACE FUNCTION tenant_data.process_inventory_valuation()
RETURNS trigger AS $$
DECLARE
    v_qty_to_deduct NUMERIC;
    v_layer RECORD;
    v_total_value NUMERIC := 0;
BEGIN
    IF NEW.transaction_type = 'out' THEN
        v_qty_to_deduct := NEW.quantity;

        FOR v_layer IN
            SELECT * FROM tenant_data.cost_layers
            WHERE product_id = NEW.product_id AND quantity_remaining > 0
            ORDER BY expiry_date ASC NULLS LAST, created_at ASC
            FOR UPDATE
        LOOP
            IF v_qty_to_deduct = 0 THEN
                EXIT;
            END IF;

            IF v_layer.quantity_remaining <= v_qty_to_deduct THEN
                v_qty_to_deduct := v_qty_to_deduct - v_layer.quantity_remaining;
                v_total_value := v_total_value + (v_layer.quantity_remaining * v_layer.unit_cost);
                UPDATE tenant_data.cost_layers SET quantity_remaining = 0 WHERE id = v_layer.id;
            ELSE
                UPDATE tenant_data.cost_layers
                SET quantity_remaining = quantity_remaining - v_qty_to_deduct
                WHERE id = v_layer.id;
                v_total_value := v_total_value + (v_qty_to_deduct * v_layer.unit_cost);
                v_qty_to_deduct := 0;
            END IF;
        END LOOP;

        IF NEW.quantity > 0 THEN
            NEW.unit_cost := v_total_value / NEW.quantity;
        END IF;
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

COMMIT;
