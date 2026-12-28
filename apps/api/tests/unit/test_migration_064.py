"""Static checks on migration 064 (bank accounts)."""

from pathlib import Path

SQL = (
    Path(__file__).resolve().parents[4] / "database" / "migrations" / "064_bank_accounts.sql"
).read_text(encoding="utf-8")

FLAT = " ".join(SQL.split())


def test_064_is_one_transaction():
    assert SQL.lstrip().splitlines()[0].startswith("--")
    assert "BEGIN;" in SQL and SQL.rstrip().endswith("COMMIT;")


def test_064_is_safe_to_rerun():
    assert FLAT.count("CREATE TABLE") == FLAT.count("CREATE TABLE IF NOT EXISTS") == 1
    assert FLAT.count("CREATE UNIQUE INDEX") == FLAT.count("CREATE UNIQUE INDEX IF NOT EXISTS")
    assert FLAT.count("DROP CONSTRAINT IF EXISTS") == FLAT.count("ADD CONSTRAINT")
    assert FLAT.count("DROP POLICY IF EXISTS") == FLAT.count("CREATE POLICY")
    assert FLAT.count("DROP TRIGGER IF EXISTS") == FLAT.count("CREATE TRIGGER")


def test_064_is_fenced_to_the_shop():
    assert "ALTER TABLE tenant_data.bank_accounts FORCE ROW LEVEL SECURITY" in FLAT
    assert "FOREIGN KEY (tenant_id, account_code) REFERENCES tenant_data.accounts (tenant_id, code)" in FLAT


def test_064_one_default_which_is_active():
    assert "ON tenant_data.bank_accounts (tenant_id) WHERE is_default" in FLAT
    assert "CHECK (is_active OR NOT is_default)" in FLAT
