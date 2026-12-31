"""Static checks of 081_storefront_orders.sql."""
from pathlib import Path

SQL = (Path(__file__).resolve().parents[4] / "database" / "migrations" / "081_storefront_orders.sql").read_text(
    encoding="utf-8"
)
FLAT = " ".join(SQL.split())


def test_one_transaction_and_safe_to_rerun():
    assert FLAT.count("BEGIN;") == 1 and FLAT.count("COMMIT;") == 1
    assert FLAT.count("ADD COLUMN IF NOT EXISTS") == 4
    assert "CREATE TABLE IF NOT EXISTS tenant_data.storefront_orders" in FLAT
    assert FLAT.count("ADD CONSTRAINT") == FLAT.count("DROP CONSTRAINT IF EXISTS") == 3


def test_ordering_is_off_until_the_shop_turns_it_on():
    assert "orders_enabled BOOLEAN NOT NULL DEFAULT FALSE" in FLAT


def test_one_shop_never_sees_anothers_orders():
    assert "ALTER TABLE tenant_data.storefront_orders FORCE ROW LEVEL SECURITY" in FLAT
    assert "USING (tenant_id = tenant_data.app_tenant_id())" in FLAT
    assert "REFERENCES tenant_data.invoices (tenant_id, id)" in FLAT
    assert "DELETE ON tenant_data.storefront_orders TO" not in FLAT
