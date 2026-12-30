"""Static checks on migration 078 (VAT forms, the address on 6.3, 6.3 on the till receipt)."""

from pathlib import Path

SQL = (
    Path(__file__).resolve().parents[4] / "database" / "migrations" / "078_vat_forms.sql"
).read_text(encoding="utf-8")

FLAT = " ".join(SQL.split())


def test_078_is_one_transaction():
    assert SQL.lstrip().splitlines()[0].startswith("--")
    assert "BEGIN;" in SQL and SQL.rstrip().endswith("COMMIT;")


def test_078_adds_the_three_settings_with_their_defaults():
    assert "ADD COLUMN IF NOT EXISTS vat_forms TEXT[] NOT NULL DEFAULT '{6.2.1,6.10}'" in FLAT
    assert "ADD COLUMN IF NOT EXISTS address_on_63 TEXT NOT NULL DEFAULT 'registered_branch'" in FLAT
    assert "CHECK (address_on_63 IN ('registered_branch', 'registered', 'branch'))" in FLAT
    assert "ADD COLUMN IF NOT EXISTS till_receipt_63 BOOLEAN NOT NULL DEFAULT true" in FLAT


def test_078_keeps_the_choice_of_a_shop_that_turned_the_branch_line_off_and_can_run_again():
    # The old flag is set back as it is copied, so a second run finds nothing to copy.
    assert (
        "SET address_on_63 = 'registered', mushak_branch_line = true WHERE NOT mushak_branch_line;"
        in FLAT
    )
