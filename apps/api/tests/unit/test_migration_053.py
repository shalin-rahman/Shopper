"""Static checks on migration 053 (packs of a product, and the running invoice number)."""

from pathlib import Path

import pytest

SQL = (
    Path(__file__).resolve().parents[4] / "database" / "migrations" / "053_product_packs.sql"
).read_text(encoding="utf-8")
FLAT = " ".join(SQL.split())


def test_053_is_one_transaction_and_can_be_rerun():
    assert SQL.lstrip().startswith("--") and SQL.rstrip().endswith("COMMIT;")
    assert FLAT.count("BEGIN;") == 1 and FLAT.count("COMMIT;") == 1
    assert FLAT.count("CREATE TABLE ") == FLAT.count("CREATE TABLE IF NOT EXISTS ")
    assert FLAT.count("ADD COLUMN ") == FLAT.count("ADD COLUMN IF NOT EXISTS ")
    assert FLAT.count("INDEX ") == FLAT.count("INDEX IF NOT EXISTS ")
    assert FLAT.count("ADD CONSTRAINT") == FLAT.count("DROP CONSTRAINT IF EXISTS")
    assert FLAT.count("CREATE POLICY") == FLAT.count("DROP POLICY IF EXISTS")
    assert FLAT.count("CREATE TRIGGER") == FLAT.count("DROP TRIGGER IF EXISTS")


@pytest.mark.parametrize("table", ["product_packs", "invoice_counters"])
def test_053_keeps_each_shop_to_its_own_rows(table):
    assert f"ALTER TABLE tenant_data.{table} ENABLE ROW LEVEL SECURITY;" in FLAT
    assert f"ALTER TABLE tenant_data.{table} FORCE ROW LEVEL SECURITY;" in FLAT
    assert f"GRANT SELECT, INSERT, UPDATE ON tenant_data.{table} TO shopper_app;" in FLAT
    assert f"GRANT ALL ON tenant_data.{table} TO shopper_migrate;" in FLAT


@pytest.mark.parametrize("table", ["po_lines", "invoice_lines"])
def test_053_a_line_names_a_pack_of_its_own_product_and_shop(table):
    constraint = FLAT.split(f"ADD CONSTRAINT {table}_pack_id_tfk", 1)[1].split(";", 1)[0]
    assert "FOREIGN KEY (tenant_id, product_id, pack_id)" in constraint
    assert "REFERENCES tenant_data.product_packs (tenant_id, product_id, id)" in constraint
    assert "qty = pack_qty * pack_factor" in FLAT.split(f"ADD CONSTRAINT {table}_pack_check", 1)[1].split(";", 1)[0]
