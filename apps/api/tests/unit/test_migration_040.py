"""Static checks on migration 040 (batch and expiry on cost layers)."""

from pathlib import Path

MIGRATIONS = Path(__file__).resolve().parents[4] / "database" / "migrations"
SQL = (MIGRATIONS / "040_batch_expiry.sql").read_text(encoding="utf-8")


def _valuation(text: str) -> str:
    start = text.index("CREATE OR REPLACE FUNCTION tenant_data.process_inventory_valuation()")
    return " ".join(text[start:text.index("$$ LANGUAGE plpgsql;", start)].split())


def test_040_is_one_transaction_and_rerunnable():
    assert SQL.count("BEGIN;") == 1 and SQL.rstrip().endswith("COMMIT;")
    assert SQL.count("ADD COLUMN") == SQL.count("ADD COLUMN IF NOT EXISTS") == 2


def test_040_changes_only_the_order_stock_leaves_in():
    old = (MIGRATIONS / "033_cost_layer_after_insert.sql").read_text(encoding="utf-8")
    expected = _valuation(old).replace(
        "ORDER BY created_at ASC", "ORDER BY expiry_date ASC NULLS LAST, created_at ASC"
    )
    assert _valuation(SQL) == expected
