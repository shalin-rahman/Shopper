"""Static checks on migration 044 (tenant table rights for shopper_migrate)."""

from pathlib import Path

SQL = (
    Path(__file__).resolve().parents[4] / "database" / "migrations" / "044_migrate_role_grants.sql"
).read_text(encoding="utf-8")
FLAT = " ".join(line for line in SQL.splitlines() if not line.startswith("--"))


def test_044_is_one_transaction():
    assert SQL.rstrip().endswith("COMMIT;")
    assert FLAT.count("BEGIN;") == 1 and FLAT.count("COMMIT;") == 1


def test_044_covers_present_and_later_tenant_tables():
    flat = " ".join(FLAT.split())
    assert "GRANT ALL ON ALL TABLES IN SCHEMA tenant_data TO shopper_migrate;" in flat
    assert "ALTER DEFAULT PRIVILEGES IN SCHEMA tenant_data GRANT ALL ON TABLES TO shopper_migrate;" in flat


def test_044_gives_the_api_role_and_the_deletion_record_nothing():
    assert "shopper_app" not in FLAT
    assert "platform" not in FLAT
