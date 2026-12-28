"""Static checks on migration 055 (the rounding of bills inside sales income)."""

from pathlib import Path

from services.ledger import SYSTEM_CODES

SQL = (
    Path(__file__).resolve().parents[4] / "database" / "migrations" / "055_rounding_in_sales.sql"
).read_text(encoding="utf-8")
FLAT = " ".join(SQL.split())


def test_055_is_one_transaction():
    assert SQL.lstrip().startswith("--") and SQL.rstrip().endswith("COMMIT;")
    assert FLAT.count("BEGIN;") == 1 and FLAT.count("COMMIT;") == 1


def test_055_gives_a_new_shop_exactly_the_accounts_the_service_posts_to():
    assert FLAT.count("(tid, '") == len(SYSTEM_CODES)
    for code in SYSTEM_CODES:
        assert f"(tid, '{code}'," in FLAT, code
    assert "5003" not in SYSTEM_CODES


def test_055_moves_the_lines_before_the_account_goes():
    lines = FLAT.index("UPDATE tenant_data.ledger_entries l SET account_code = '4000'")
    balance = FLAT.index("SET current_balance = a.current_balance + m.net")
    assert lines < balance < FLAT.index("DELETE FROM tenant_data.accounts WHERE code = '5003' AND is_system;")
