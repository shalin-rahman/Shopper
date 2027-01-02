from pathlib import Path

SQL = (Path(__file__).resolve().parents[4] / "database" / "migrations" / "088_bangla_qr.sql").read_text(
    encoding="utf-8")


def test_088_is_one_transaction_and_safe_to_rerun():
    assert SQL.count("BEGIN;") == 1 and SQL.rstrip().endswith("COMMIT;")
    assert "ALTER TABLE platform.tenant_settings ADD COLUMN IF NOT EXISTS bangla_qr TEXT;" in SQL
