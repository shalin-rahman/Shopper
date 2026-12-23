"""The seed script must insert into supplier columns that exist (migration 019)."""
import re
from pathlib import Path

DATABASE = Path(__file__).resolve().parents[4] / "database"


def test_supplier_columns_exist():
    seed = (DATABASE / "seed_from_json.py").read_text(encoding="utf-8")
    schema = (DATABASE / "migrations" / "019_suppliers_po.sql").read_text(encoding="utf-8")
    table = re.search(r"CREATE TABLE IF NOT EXISTS tenant_data\.suppliers \((.*?)\n\);", schema, re.S).group(1)
    columns = {line.split()[0] for line in table.splitlines() if line.strip()}

    used = re.search(r"INSERT INTO tenant_data\.suppliers \(([^)]*)\)", seed).group(1)

    assert {c.strip() for c in used.split(",")} <= columns
