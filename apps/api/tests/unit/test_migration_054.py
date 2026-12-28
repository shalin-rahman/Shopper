"""Static checks on migration 054 (rounding as a shop setting, and its account)."""

from pathlib import Path

import pytest

from services.ledger import SYSTEM_CODES

SQL = (
    Path(__file__).resolve().parents[4] / "database" / "migrations" / "054_rounding.sql"
).read_text(encoding="utf-8")
FLAT = " ".join(SQL.split())


def test_054_is_one_transaction_and_can_be_rerun():
    assert SQL.lstrip().startswith("--") and SQL.rstrip().endswith("COMMIT;")
    assert FLAT.count("BEGIN;") == 1 and FLAT.count("COMMIT;") == 1
    assert FLAT.count("ADD COLUMN ") == FLAT.count("ADD COLUMN IF NOT EXISTS ")
    assert FLAT.count("ADD CONSTRAINT") == FLAT.count("DROP CONSTRAINT IF EXISTS") == 3


@pytest.mark.parametrize("column", ["sale_line_decimals", "purchase_line_decimals", "bill_total_decimals"])
def test_054_changes_nothing_for_a_shop_until_it_chooses(column):
    assert f"ADD COLUMN IF NOT EXISTS {column} SMALLINT NOT NULL DEFAULT 2" in FLAT
    assert f"CHECK ({column} BETWEEN 0 AND 2)" in FLAT


def test_054_adds_no_rounding_to_old_invoices():
    assert "ADD COLUMN IF NOT EXISTS rounding NUMERIC(18, 4) NOT NULL DEFAULT 0" in FLAT


def test_054_gives_every_shop_every_account_the_service_posts_to():
    for code in SYSTEM_CODES:
        assert f"(tid, '{code}'," in FLAT, code
    assert "'5003', 'Rounding', 'রাউন্ডিং', 'expense', true" in FLAT
    assert "ON CONFLICT (tenant_id, code) DO NOTHING;" in FLAT
    assert "SELECT tenant_data.provision_system_accounts(id) FROM platform.tenants;" in FLAT
