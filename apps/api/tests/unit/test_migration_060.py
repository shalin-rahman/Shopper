"""Static checks on migration 060 (change log)."""

from pathlib import Path

SQL = (
    Path(__file__).resolve().parents[4] / "database" / "migrations" / "060_change_log.sql"
).read_text(encoding="utf-8")

FLAT = " ".join(SQL.split())


def test_060_is_one_transaction():
    assert SQL.lstrip().splitlines()[0].startswith("--")
    assert "BEGIN;" in SQL and SQL.rstrip().endswith("COMMIT;")


def test_060_can_run_again():
    assert "CREATE INDEX IF NOT EXISTS idx_audit_tenant_changed" in FLAT
    assert "(tenant_id, changed_at DESC, id DESC)" in FLAT
    assert "CREATE OR REPLACE FUNCTION" in FLAT
    assert FLAT.count("CREATE TRIGGER") == FLAT.count("DROP TRIGGER IF EXISTS")


def test_060_never_touches_logged_rows():
    assert "UPDATE tenant_data.audit_log" not in FLAT
    assert "DELETE FROM" not in FLAT


def test_060_logs_the_tables():
    for table in (
        "staff", "customers", "suppliers", "branches", "expenses", "customer_collections",
        "supplier_payments", "purchase_orders", "account_transfers", "product_categories",
        "expense_categories",
    ):
        assert f"'{table}'" in FLAT, table
    assert "ON tenant_data.invoices" in FLAT
    assert "ON platform.tenant_settings" in FLAT


def test_060_staff_and_settings_drop_secrets():
    assert "(password|secret|_key$|^sslcommerz_|^bkash_|^nagad_)" in FLAT
    assert "WHEN t = 'staff' THEN 'audit_private_change_fn'" in FLAT
    settings = FLAT[FLAT.index("CREATE TRIGGER trg_audit_tenant_settings"):]
    assert "audit_private_change_fn()" in settings
