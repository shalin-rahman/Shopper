"""Static checks on migration 070 (supplier invoice, input VAT and receiving in parts)."""

from pathlib import Path

SQL = (
    Path(__file__).resolve().parents[4] / "database" / "migrations" / "070_purchase_vat.sql"
).read_text(encoding="utf-8")

FLAT = " ".join(SQL.split())
TABLES = ("purchase_receipts", "purchase_receipt_lines")


def test_070_is_one_transaction():
    assert SQL.lstrip().splitlines()[0].startswith("--")
    assert "BEGIN;" in SQL and SQL.rstrip().endswith("COMMIT;")


def test_070_is_safe_to_rerun():
    assert FLAT.count("ADD COLUMN") == FLAT.count("ADD COLUMN IF NOT EXISTS") == 6
    assert FLAT.count("CREATE TABLE") == FLAT.count("CREATE TABLE IF NOT EXISTS") == 2
    assert FLAT.count("CREATE UNIQUE INDEX") == FLAT.count("CREATE UNIQUE INDEX IF NOT EXISTS")
    assert FLAT.count("CREATE INDEX") == FLAT.count("CREATE INDEX IF NOT EXISTS")
    assert FLAT.count("DROP CONSTRAINT IF EXISTS") == FLAT.count("ADD CONSTRAINT")
    assert FLAT.count("DROP POLICY IF EXISTS") == FLAT.count("CREATE POLICY")
    assert FLAT.count("DROP TRIGGER IF EXISTS") == FLAT.count("CREATE TRIGGER")


def test_070_new_tables_are_fenced_to_the_shop():
    for table in TABLES:
        assert f"ALTER TABLE tenant_data.{table} FORCE ROW LEVEL SECURITY" in FLAT
        assert f"GRANT SELECT, INSERT ON tenant_data.{table} TO shopper_app" in FLAT
    for key, parent in (
        ("po_id", "purchase_orders"), ("branch_id", "branches"), ("receipt_id", "purchase_receipts"),
        ("po_line_id", "po_lines"), ("product_id", "products"),
    ):
        assert f"FOREIGN KEY (tenant_id, {key}) REFERENCES tenant_data.{parent} (tenant_id, id)" in FLAT


def test_070_a_rerun_keeps_the_admins_choice_and_later_orders():
    guard = FLAT.index("column_name = 'vat_registered'")
    assert guard < FLAT.index("SET vat_registered = true") < FLAT.index("END IF;")
    # A closed order has lines that never came: only orders without a receipt are filled.
    assert FLAT.count("NOT EXISTS (SELECT 1 FROM tenant_data.purchase_receipts r WHERE r.po_id = o.id)") == 2
    assert "AND NOT o.is_opening" in FLAT


def test_070_an_order_has_a_received_total_only_while_it_is_partly_received():
    assert "CHECK ((status = 'partially_received') = (received_total IS NOT NULL))" in FLAT
