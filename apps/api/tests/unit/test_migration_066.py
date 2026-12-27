"""Static checks on migration 066 (voided and replaced entries)."""

from pathlib import Path

SQL = (
    Path(__file__).resolve().parents[4] / "database" / "migrations" / "066_money_voids.sql"
).read_text(encoding="utf-8")

FLAT = " ".join(SQL.split())


def test_066_is_one_transaction():
    assert SQL.lstrip().startswith("--")
    assert FLAT.count("BEGIN;") == 1 and SQL.rstrip().endswith("COMMIT;")


def test_066_is_safe_to_rerun():
    assert FLAT.count("ADD COLUMN") == FLAT.count("ADD COLUMN IF NOT EXISTS")
    # one more drop: the supplier payment number may be used again once its payment is voided
    assert (FLAT.count("DROP CONSTRAINT IF EXISTS"), FLAT.count("ADD CONSTRAINT")) == (3, 2)
    assert FLAT.count("INDEX") == FLAT.count("INDEX IF NOT EXISTS") + FLAT.count("DROP INDEX IF EXISTS")


def test_066_covers_every_kind_of_entry():
    for table in ("expenses", "customer_collections", "supplier_payments", "invoice_settlements",
                  "account_transfers", "stock_transactions"):
        assert f"'{table}'" in FLAT
    assert "expense_categories ADD COLUMN IF NOT EXISTS is_active BOOLEAN NOT NULL DEFAULT true" in FLAT


def test_066_staff_and_shift_are_of_the_same_shop():
    assert "FOREIGN KEY (tenant_id, voided_by)" in FLAT
    assert "FOREIGN KEY (tenant_id, void_shift_id)" in FLAT
