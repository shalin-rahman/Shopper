"""Static checks on migration 038 (shop profile printed on invoices)."""

from pathlib import Path

from schemas import TenantSettingsOut

SQL = (Path(__file__).resolve().parents[4] / "database" / "migrations" / "038_shop_profile.sql").read_text(
    encoding="utf-8"
)


def test_038_is_one_transaction_and_rerunnable():
    assert SQL.count("BEGIN;") == 1 and SQL.rstrip().endswith("COMMIT;")
    assert SQL.count("ADD COLUMN") == SQL.count("ADD COLUMN IF NOT EXISTS")


def test_038_adds_every_profile_field_the_api_returns():
    from routers.settings import PROFILE_FIELDS

    for name in PROFILE_FIELDS:
        if name not in ("invoice_terms", "bangla_qr"):  # added by 065 and 088
            assert f"ADD COLUMN IF NOT EXISTS {name} TEXT" in SQL
        assert name in TenantSettingsOut.model_fields
