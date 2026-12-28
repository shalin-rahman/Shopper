"""Static checks on migration 063 (expense payee, receipts and templates)."""

from pathlib import Path

SQL = (
    Path(__file__).resolve().parents[4] / "database" / "migrations" / "063_expense_details.sql"
).read_text(encoding="utf-8")

FLAT = " ".join(SQL.split())


def test_063_is_one_transaction():
    assert SQL.lstrip().splitlines()[0].startswith("--")
    assert "BEGIN;" in SQL and SQL.rstrip().endswith("COMMIT;")


def test_063_is_safe_to_rerun():
    assert FLAT.count("ADD COLUMN") == FLAT.count("ADD COLUMN IF NOT EXISTS") == 4
    assert FLAT.count("CREATE TABLE") == FLAT.count("CREATE TABLE IF NOT EXISTS") == 2
    assert FLAT.count("CREATE UNIQUE INDEX") == FLAT.count("CREATE UNIQUE INDEX IF NOT EXISTS")
    assert FLAT.count("DROP CONSTRAINT IF EXISTS") == FLAT.count("ADD CONSTRAINT")
    assert FLAT.count("DROP POLICY IF EXISTS") == FLAT.count("CREATE POLICY")
    assert FLAT.count("DROP TRIGGER IF EXISTS") == FLAT.count("CREATE TRIGGER")


def test_063_new_tables_are_fenced_to_the_shop():
    for table in ("expense_templates", "expense_receipts"):
        assert f"ALTER TABLE tenant_data.{table} FORCE ROW LEVEL SECURITY" in FLAT
        assert f"ON tenant_data.{table} TO shopper_app" in FLAT
    assert "FOREIGN KEY (tenant_id, expense_id) REFERENCES tenant_data.expenses (tenant_id, id)" in FLAT


def test_063_one_expense_per_template_and_month():
    assert "ON tenant_data.expenses (tenant_id, template_id, template_month) WHERE template_id IS NOT NULL" in FLAT
