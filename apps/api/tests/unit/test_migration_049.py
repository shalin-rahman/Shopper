"""Static checks on migration 049 (journals, new accounts, no more collection trigger)."""

from pathlib import Path

import pytest

from services.ledger import ROUNDING, SYSTEM_CODES

SQL = (
    Path(__file__).resolve().parents[4] / "database" / "migrations" / "049_ledger_posting.sql"
).read_text(encoding="utf-8")
FLAT = " ".join(SQL.split())


def test_049_is_one_transaction_and_can_be_rerun():
    assert SQL.lstrip().startswith("--") and SQL.rstrip().endswith("COMMIT;")
    assert FLAT.count("BEGIN;") == 1 and FLAT.count("COMMIT;") == 1
    assert FLAT.count("ADD CONSTRAINT") == FLAT.count("DROP CONSTRAINT IF EXISTS")


@pytest.mark.parametrize("column", ["journal_id UUID", "entry_date DATE", "branch_id UUID", "created_by UUID"])
def test_049_adds_the_columns(column):
    assert f"ADD COLUMN IF NOT EXISTS {column}" in FLAT


def test_049_dates_old_rows_in_dhaka_without_filling_the_audit_log():
    off = FLAT.index("DISABLE TRIGGER trg_audit_ledger_entries")
    fill = FLAT.index("SET entry_date = (created_at AT TIME ZONE 'Asia/Dhaka')::date WHERE entry_date IS NULL")
    on = FLAT.index("ENABLE TRIGGER trg_audit_ledger_entries")
    assert off < fill < on < FLAT.index("ALTER COLUMN entry_date SET NOT NULL")
    assert "ALTER COLUMN entry_date SET DEFAULT CURRENT_DATE" in FLAT
    assert "ON tenant_data.ledger_entries (tenant_id, entry_date, account_code)" in FLAT


@pytest.mark.parametrize("column, parent", [("branch_id", "branches"), ("created_by", "staff")])
def test_049_links_stay_inside_the_shop(column, parent):
    assert f"FOREIGN KEY (tenant_id, {column}) REFERENCES tenant_data.{parent} (tenant_id, id)" in FLAT


def test_049_gives_every_shop_every_account_the_service_posts_to():
    for code in set(SYSTEM_CODES) - {ROUNDING}:  # 054 adds that one.
        assert f"(tid, '{code}'," in FLAT, code
    assert "ON CONFLICT (tenant_id, code) DO NOTHING;" in FLAT
    assert "SELECT tenant_data.provision_system_accounts(id) FROM platform.tenants;" in FLAT


def test_049_drops_the_collection_trigger():
    trigger = FLAT.index("DROP TRIGGER IF EXISTS trg_customer_collection_ledger ON tenant_data.customer_collections;")
    assert trigger < FLAT.index("DROP FUNCTION IF EXISTS tenant_data.apply_customer_collection();")
