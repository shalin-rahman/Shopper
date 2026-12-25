"""POS sync sends the stock held at the till's branch, not the tenant-wide total."""

from decimal import Decimal
from uuid import UUID

import pytest

from routers.pos import pos_sync_data

SHOP = UUID("00000000-0000-0000-0000-0000000000b2")
TENANT = UUID("00000000-0000-0000-0000-0000000000a1")


def _flat(sql):
    return " ".join(sql.split())


class Branch:
    async def resolve(self, conn):
        return SHOP


class Conn:
    def __init__(self):
        self.calls = []

    async def fetch(self, sql, *args):
        if "FROM tenant_data.product_packs" in sql:
            return []
        self.calls.append((_flat(sql), args))
        if "product_categories" in sql:
            return [{"id": UUID(int=5), "name_en": "Food", "name_bn": None}]
        return [{"id": UUID(int=1), "stock_quantity": 3, "unit": "kg"}]

    async def fetchval(self, sql, *args):
        self.calls.append((_flat(sql), args))
        return Decimal("7.5")

    async def fetchrow(self, sql, *args):
        assert "sale_line_decimals" in sql
        return {"sale_line_decimals": 1, "purchase_line_decimals": 2, "bill_total_decimals": 0}


class Tx:
    def __init__(self, conn):
        self.conn = conn

    async def __aenter__(self):
        return self.conn

    async def __aexit__(self, *exc):
        return False


class Ctx:
    tenant_id = TENANT

    def __init__(self, conn):
        self.conn = conn

    def transaction(self):
        return Tx(self.conn)


@pytest.mark.asyncio
async def test_sync_reads_the_branch_stock_level():
    conn = Conn()

    out = await pos_sync_data(Ctx(conn), None, Branch())

    sql, args = next(c for c in conn.calls if "FROM tenant_data.products" in c[0])
    assert "LEFT JOIN tenant_data.stock_levels sl ON sl.product_id = p.id AND sl.branch_id = $1" in sql
    assert "COALESCE(sl.quantity, 0) AS stock_quantity" in sql
    assert "p.stock_quantity" not in sql
    assert args == (SHOP,)
    assert out["branch_id"] == SHOP
    assert out["products"] == [{"id": UUID(int=1), "stock_quantity": 3, "unit": "kg", "allow_decimal": True, "packs": []}]
    assert len(out["categories"]) == 1


@pytest.mark.asyncio
async def test_sync_sends_the_shop_default_vat_rate():
    conn = Conn()

    out = await pos_sync_data(Ctx(conn), None, Branch())

    sql, args = next(c for c in conn.calls if "tenant_settings" in c[0])
    assert sql == "SELECT default_vat_rate_pct FROM platform.tenant_settings WHERE tenant_id = $1"
    assert args == (TENANT,)
    assert out["default_vat_rate_pct"] == Decimal("7.5")
    assert (out["sale_line_decimals"], out["bill_total_decimals"]) == (1, 0)
