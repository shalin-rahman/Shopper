"""Static checks on migration 062 (staff details and pay)."""

from pathlib import Path

SQL = (
    Path(__file__).resolve().parents[4] / "database" / "migrations" / "062_staff_pay.sql"
).read_text(encoding="utf-8")

FLAT = " ".join(SQL.split())


def test_062_is_one_transaction():
    assert SQL.lstrip().splitlines()[0].startswith("--")
    assert "BEGIN;" in SQL and SQL.rstrip().endswith("COMMIT;")


def test_062_adds_optional_columns_safe_to_rerun():
    for column in (
        "phone TEXT", "email TEXT", "address TEXT", "joined_on DATE", "emergency_contact TEXT",
        "monthly_salary NUMERIC(18,4)", "paid_staff_id UUID", "pay_month DATE", "pay_kind TEXT",
    ):
        assert f"ADD COLUMN IF NOT EXISTS {column}" in FLAT, column
    assert FLAT.count("ADD COLUMN") == FLAT.count("ADD COLUMN IF NOT EXISTS")


def test_062_a_payment_names_staff_of_the_same_shop_and_a_whole_month():
    assert "FOREIGN KEY (tenant_id, paid_staff_id) REFERENCES tenant_data.staff (tenant_id, id)" in FLAT
    assert "pay_kind IN ('salary', 'advance')" in FLAT
    assert "EXTRACT(DAY FROM pay_month) = 1" in FLAT
    assert FLAT.count("DROP CONSTRAINT IF EXISTS") == FLAT.count("ADD CONSTRAINT")
