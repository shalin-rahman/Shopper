"""Static checks on migration 061 (branch details on papers)."""

from pathlib import Path

SQL = (
    Path(__file__).resolve().parents[4] / "database" / "migrations" / "061_branch_details.sql"
).read_text(encoding="utf-8")

FLAT = " ".join(SQL.split())


def test_061_is_one_transaction():
    assert SQL.lstrip().splitlines()[0].startswith("--")
    assert "BEGIN;" in SQL and SQL.rstrip().endswith("COMMIT;")


def test_061_adds_optional_branch_columns_and_the_setting():
    for column in ("address_en TEXT", "address_bn TEXT", "phone TEXT", "manager_id UUID"):
        assert f"ADD COLUMN IF NOT EXISTS {column}" in FLAT, column
    assert "ADD COLUMN IF NOT EXISTS mushak_branch_line BOOLEAN NOT NULL DEFAULT true" in FLAT
    assert FLAT.count("ADD COLUMN") == FLAT.count("ADD COLUMN IF NOT EXISTS")


def test_061_keeps_the_copy_order_free_of_a_cycle():
    # staff.branch_id already points at branches.
    assert "REFERENCES" not in FLAT
