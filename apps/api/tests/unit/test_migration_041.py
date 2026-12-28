"""Static checks on migration 041 (invoice balance to 2 decimals, seller on the invoice)."""

from pathlib import Path

SQL = (
    Path(__file__).resolve().parents[4] / "database" / "migrations" / "041_invoice_rounding.sql"
).read_text(encoding="utf-8")
FLAT = " ".join(SQL.split())


def test_041_is_one_transaction():
    assert SQL.lstrip().splitlines()[0].startswith("--")
    assert SQL.rstrip().endswith("COMMIT;")
    assert FLAT.count("BEGIN;") == 1 and FLAT.count("COMMIT;") == 1


def test_041_rounds_what_is_due_and_still_subtracts_refunds():
    assert "balance_due = GREATEST(ROUND(total_amount - v_paid, 2), 0)" in FLAT
    assert "WHEN ROUND(total_amount - v_paid, 2) <= 0 THEN 'paid'" in FLAT
    assert "FROM tenant_data.payment_refunds r" in FLAT


def test_041_links_the_seller_within_the_shop():
    assert "ADD COLUMN IF NOT EXISTS created_by UUID" in FLAT
    assert "FOREIGN KEY (tenant_id, created_by) REFERENCES tenant_data.staff (tenant_id, id)" in FLAT
