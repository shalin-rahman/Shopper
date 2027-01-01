-- Editing only the note of a write-off must leave its cost layers, batches and loss as they were.
-- The API sets shopper.keep_layers for that one insert. Release with the API.
BEGIN;

CREATE OR REPLACE FUNCTION tenant_data.process_inventory_valuation()
RETURNS trigger AS $$
DECLARE
    v_qty_to_deduct NUMERIC;
    v_layer RECORD;
    v_total_value NUMERIC := 0;
BEGIN
    IF NEW.transaction_type = 'out' AND current_setting('shopper.keep_layers', true) IS DISTINCT FROM 'on' THEN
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
