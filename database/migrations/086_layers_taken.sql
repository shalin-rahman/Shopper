-- Changing or cancelling a write-off must put the goods back in the batches they came from.
-- The valuation trigger now notes what each movement took. Older movements have no note. Release with the API.
BEGIN;

ALTER TABLE tenant_data.stock_transactions ADD COLUMN IF NOT EXISTS layers_taken JSONB;

CREATE OR REPLACE FUNCTION tenant_data.process_inventory_valuation()
RETURNS trigger AS $$
DECLARE
    v_qty_to_deduct NUMERIC;
    v_take NUMERIC;
    v_layer RECORD;
    v_total_value NUMERIC := 0;
    v_taken JSONB := '[]'::jsonb;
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

            v_take := LEAST(v_layer.quantity_remaining, v_qty_to_deduct);
            UPDATE tenant_data.cost_layers SET quantity_remaining = quantity_remaining - v_take WHERE id = v_layer.id;
            v_total_value := v_total_value + (v_take * v_layer.unit_cost);
            v_qty_to_deduct := v_qty_to_deduct - v_take;
            v_taken := v_taken || jsonb_build_object('layer', v_layer.id, 'qty', v_take);
        END LOOP;

        NEW.layers_taken := v_taken;
        IF NEW.quantity > 0 THEN
            NEW.unit_cost := v_total_value / NEW.quantity;
        END IF;
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

COMMIT;
