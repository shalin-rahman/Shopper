"""Static checks on migration 069 (platform billing and closed shops)."""

from pathlib import Path

SQL = (
    Path(__file__).resolve().parents[4] / "database" / "migrations" / "069_platform_billing.sql"
).read_text(encoding="utf-8")

FLAT = " ".join(SQL.split())


def test_069_is_one_transaction():
    assert SQL.lstrip().startswith("--")
    assert FLAT.count("BEGIN;") == 1 and SQL.rstrip().endswith("COMMIT;")


def test_069_is_safe_to_rerun():
    assert FLAT.count("ADD COLUMN ") == FLAT.count("ADD COLUMN IF NOT EXISTS")
    assert FLAT.count("CREATE UNIQUE INDEX ") == FLAT.count("CREATE UNIQUE INDEX IF NOT EXISTS")
    assert "DROP CONSTRAINT IF EXISTS billing_transactions_tenant_id_fkey" in FLAT
    assert "t.closed_at IS NULL" in FLAT


def test_069_gives_no_shop_a_trial_end():
    assert "trial_ends_at" not in FLAT


def test_069_keeps_payments_of_a_deleted_shop():
    assert "REFERENCES platform.tenants (id) ON DELETE SET NULL" in FLAT
    assert "ON platform.subscriptions (tenant_id) WHERE status = 'active'" in FLAT
