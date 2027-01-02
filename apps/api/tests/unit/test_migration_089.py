"""Static checks of 089_quotations.sql."""
from pathlib import Path

from services.migration_service import TENANT_EXPORT_TABLES

SQL = (Path(__file__).resolve().parents[4] / "database" / "migrations" / "089_quotations.sql").read_text(
    encoding="utf-8"
)
FLAT = " ".join(SQL.split())


def test_one_transaction_and_safe_to_rerun():
    assert FLAT.count("BEGIN;") == 1 and FLAT.count("COMMIT;") == 1
    assert FLAT.count("CREATE TABLE ") == FLAT.count("CREATE TABLE IF NOT EXISTS") == 2
    assert FLAT.count("CREATE INDEX ") == FLAT.count("CREATE INDEX IF NOT EXISTS")
    assert FLAT.count("ADD CONSTRAINT") == FLAT.count("DROP CONSTRAINT IF EXISTS") == 5


def test_a_quotation_is_good_for_a_week_unless_the_shop_says_otherwise():
    assert "quotation_days INT NOT NULL DEFAULT 7" in FLAT
    assert "CHECK (quotation_days BETWEEN 1 AND 365)" in FLAT


def test_the_rounding_of_the_day_is_kept():
    assert "sale_line_decimals SMALLINT NOT NULL, bill_total_decimals SMALLINT NOT NULL" in FLAT


def test_one_shop_never_sees_anothers_quotations():
    for table in ("quotations", "quotation_counters"):
        assert f"ALTER TABLE tenant_data.{table} FORCE ROW LEVEL SECURITY" in FLAT
        assert table in TENANT_EXPORT_TABLES
    assert FLAT.count("USING (tenant_id = tenant_data.app_tenant_id())") == 2
    assert "GRANT SELECT, INSERT, UPDATE, DELETE" not in FLAT
    assert FLAT.count("(tenant_id, id);") == 4


def test_changes_are_logged():
    assert "AFTER INSERT OR UPDATE OR DELETE ON tenant_data.quotations" in FLAT
