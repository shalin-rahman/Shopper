from pathlib import Path

SQL = (Path(__file__).resolve().parents[4] / "database" / "migrations" / "086_layers_taken.sql").read_text(
    encoding="utf-8")


def test_086_is_one_transaction_and_safe_to_rerun():
    assert "BEGIN;" in SQL and SQL.rstrip().endswith("COMMIT;")
    assert "ADD COLUMN IF NOT EXISTS layers_taken" in SQL
    assert "CREATE OR REPLACE FUNCTION tenant_data.process_inventory_valuation()" in SQL
    assert "current_setting('shopper.keep_layers', true) IS DISTINCT FROM 'on'" in SQL
    assert "ORDER BY expiry_date ASC NULLS LAST, created_at ASC" in SQL
