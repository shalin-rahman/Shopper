"""Static checks of 090_vat_deductions.sql."""
from pathlib import Path

from services.migration_service import TENANT_EXPORT_TABLES

SQL = (Path(__file__).resolve().parents[4] / "database" / "migrations" / "090_vat_deductions.sql").read_text(
    encoding="utf-8"
)
FLAT = " ".join(SQL.split())


def test_one_transaction_and_safe_to_rerun():
    assert FLAT.count("BEGIN;") == 1 and FLAT.count("COMMIT;") == 1
    assert FLAT.count("CREATE TABLE ") == FLAT.count("CREATE TABLE IF NOT EXISTS") == 2
    assert FLAT.count("INDEX IF NOT EXISTS") == 3
    assert FLAT.count("ADD CONSTRAINT") == FLAT.count("DROP CONSTRAINT IF EXISTS") == 6


def test_one_shop_never_sees_anothers_deductions():
    for table in ("vat_deductions", "vat_deduction_counters"):
        assert f"ALTER TABLE tenant_data.{table} FORCE ROW LEVEL SECURITY" in FLAT
        assert table in TENANT_EXPORT_TABLES
    assert FLAT.count("USING (tenant_id = tenant_data.app_tenant_id())") == 2
    assert "DELETE ON tenant_data.vat_deductions TO" not in FLAT
    assert FLAT.count("FOREIGN KEY (tenant_id,") == 6


def test_a_certificate_is_numbered_once_and_only_when_whole():
    assert "UNIQUE (tenant_id, certificate_no)" in FLAT and "UNIQUE (tenant_id, payment_id)" in FLAT
    assert "(certificate_no IS NULL) = (deposit_method IS NULL)" in FLAT


def test_changes_are_logged():
    assert "AFTER INSERT OR UPDATE OR DELETE ON tenant_data.vat_deductions" in FLAT
