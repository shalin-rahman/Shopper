"""Static checks on migration 047 (supplier tax numbers, buyer details on the invoice)."""

from pathlib import Path

SQL = (
    Path(__file__).resolve().parents[4] / "database" / "migrations" / "047_party_tax.sql"
).read_text(encoding="utf-8")
FLAT = " ".join(SQL.split())


def test_047_is_one_transaction_and_can_be_rerun():
    assert SQL.lstrip().startswith("--") and SQL.rstrip().endswith("COMMIT;")
    assert FLAT.count("BEGIN;") == 1 and FLAT.count("COMMIT;") == 1
    assert FLAT.count("ADD COLUMN") == FLAT.count("ADD COLUMN IF NOT EXISTS") == 9


def test_047_fills_old_invoices_once_and_leaves_drafts():
    # A filled invoice has a name, so a rerun cannot bring in a later edit of the customer.
    assert "AND i.status <> 'draft' AND i.buyer_name_en IS NULL;" in FLAT
    assert "c.tenant_id = i.tenant_id AND c.id = i.customer_id" in FLAT
