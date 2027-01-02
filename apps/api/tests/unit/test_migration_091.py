"""Static checks of 091_serial_numbers.sql."""
from pathlib import Path

from services.migration_service import TENANT_EXPORT_TABLES

SQL = (Path(__file__).resolve().parents[4] / "database" / "migrations" / "091_serial_numbers.sql").read_text(
    encoding="utf-8"
)
FLAT = " ".join(SQL.split())


def test_one_transaction_and_safe_to_rerun():
    assert FLAT.count("BEGIN;") == 1 and FLAT.count("COMMIT;") == 1
    assert FLAT.count("CREATE TABLE ") == FLAT.count("CREATE TABLE IF NOT EXISTS") == 2
    assert FLAT.count("INDEX IF NOT EXISTS") == 6
    assert FLAT.count("ADD COLUMN ") == FLAT.count("ADD COLUMN IF NOT EXISTS") == 3
    assert FLAT.count("ADD CONSTRAINT") == FLAT.count("DROP CONSTRAINT IF EXISTS") == 7


def test_one_shop_never_sees_anothers_numbers():
    for table in ("serial_numbers", "serial_events"):
        assert f"ALTER TABLE tenant_data.{table} FORCE ROW LEVEL SECURITY" in FLAT
    assert FLAT.count("USING (tenant_id = tenant_data.app_tenant_id())") == 2
    assert FLAT.count("FOREIGN KEY (tenant_id,") == 7
    order = [TENANT_EXPORT_TABLES.index(t) for t in ("invoice_lines", "serial_numbers", "serial_events")]
    assert order == sorted(order)


def test_a_number_is_in_stock_once():
    assert "ON tenant_data.serial_numbers (tenant_id, serial_no) WHERE status = 'in_stock'" in FLAT
    assert "UNIQUE (tenant_id, product_id, serial_no)" in FLAT


def test_the_history_is_only_added_to():
    assert "GRANT SELECT, INSERT ON tenant_data.serial_events TO shopper_app" in FLAT


def test_products_start_unmarked():
    assert "has_serials BOOLEAN NOT NULL DEFAULT false" in FLAT
