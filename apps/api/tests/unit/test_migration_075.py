import re
from pathlib import Path

SQL = (Path(__file__).resolve().parents[4] / "database" / "migrations" / "075_public_limits.sql").read_text(
    encoding="utf-8"
)
FLAT = " ".join(SQL.split())


def test_one_rerunnable_transaction():
    assert SQL.startswith("--")
    assert SQL.count("BEGIN;") == 1 and SQL.rstrip().endswith("COMMIT;")
    assert "CREATE TABLE IF NOT EXISTS platform.registration_tries" in FLAT
    assert "CREATE INDEX IF NOT EXISTS" in FLAT


def test_refused_is_a_shop_status():
    assert FLAT.index("DROP CONSTRAINT IF EXISTS tenants_status_check") < FLAT.index(
        "ADD CONSTRAINT tenants_status_check"
    )
    for status in ("trialing", "active", "past_due", "suspended", "canceled", "deleted", "pending", "refused"):
        assert f"'{status}'" in FLAT


def test_the_bangla_report_names_every_status():
    from routers.platform_reports import _BN

    sql = (Path(__file__).resolve().parents[4] / "database" / "migrations" / "075_public_limits.sql").read_text(
        encoding="utf-8"
    )
    statuses = re.findall(r"'(\w+)'", re.search(r"CHECK \(status IN \((.*?)\)\)", sql)[1])
    assert not set(statuses) - set(_BN)
