"""Static checks on migration 052 (credit terms and opening dues of customers and suppliers)."""

from pathlib import Path

import pytest

SQL = (
    Path(__file__).resolve().parents[4] / "database" / "migrations" / "052_party_credit.sql"
).read_text(encoding="utf-8")
FLAT = " ".join(SQL.split())


def test_052_is_one_transaction_and_can_be_rerun():
    assert SQL.lstrip().startswith("--") and SQL.rstrip().endswith("COMMIT;")
    assert FLAT.count("BEGIN;") == 1 and FLAT.count("COMMIT;") == 1
    assert FLAT.count("ADD COLUMN ") == FLAT.count("ADD COLUMN IF NOT EXISTS ")
    assert FLAT.count("INDEX ") == FLAT.count("INDEX IF NOT EXISTS ")
    assert FLAT.count("ADD CONSTRAINT") == FLAT.count("DROP CONSTRAINT IF EXISTS")


@pytest.mark.parametrize("column", [
    "default_credit_limit NUMERIC(18, 4);",
    "credit_allowed BOOLEAN NOT NULL DEFAULT true",
    "credit_unlimited BOOLEAN NOT NULL DEFAULT false",
    "credit_limit NUMERIC(18, 4);",
    "over_credit_limit BOOLEAN NOT NULL DEFAULT false",
])
def test_052_changes_nothing_for_a_shop_until_it_chooses(column):
    assert f"ADD COLUMN IF NOT EXISTS {column}" in FLAT


def test_052_marks_opening_dues_on_both_sides_once_for_each_party():
    assert FLAT.count("is_opening BOOLEAN NOT NULL DEFAULT false") == 2
    assert "tenant_data.invoices (tenant_id, customer_id) WHERE is_opening" in FLAT
    assert "tenant_data.purchase_orders (tenant_id, supplier_id) WHERE is_opening" in FLAT
