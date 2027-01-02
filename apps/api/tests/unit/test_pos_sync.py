"""POS sync sends the stock held at the till's branch, not the tenant-wide total."""

from decimal import Decimal
from uuid import UUID

import pytest

from routers.pos import sync_payload

SHOP = UUID("00000000-0000-0000-0000-0000000000b2")
TENANT = UUID("00000000-0000-0000-0000-0000000000a1")


def _flat(sql):
    return " ".join(sql.split())


class Branch:
    async def resolve(self, conn):
        return SHOP


class Conn:
    settings = {"default_vat_rate_pct": Decimal("7.5"), "legal_title_en": "Rahim Store", "address_en": "12 Road",
                "bin": "000123456-0101", "cashier_discount_limit_pct": Decimal("5"),
                "catalog_note_hours": 2, "catalog_warn_hours": 48, "phone_sale_days": 90,
                "pay_bkash_no": "01700", "bangla_qr": "000201", "invoice_footer_bn": "ধন্যবাদ"}

    def __init__(self):
        self.calls = []

    async def fetch(self, sql, *args):
        if "FROM tenant_data.product_packs" in sql:
            return []
        if "tenant_data.customers" in sql:
            return []
        self.calls.append((_flat(sql), args))
        if "product_categories" in sql:
            return [{"id": UUID(int=5), "name_en": "Food", "name_bn": None}]
        return [{"id": UUID(int=1), "stock_quantity": 3, "unit": "kg"}]

    async def fetchval(self, sql, *args):
        return "2026-12-29T00:00:00+00:00"

    async def execute(self, sql, *args):
        pass

    async def fetchrow(self, sql, *args):
        if "sale_line_decimals" not in sql:
            self.calls.append((_flat(sql), args))
            return self.settings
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
    subdomain = "rahim"

    def __init__(self, conn):
        self.conn = conn

    def transaction(self):
        return Tx(self.conn)


@pytest.mark.asyncio
async def test_sync_reads_the_branch_stock_level():
    conn = Conn()

    out = await sync_payload(Ctx(conn), Branch())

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

    out = await sync_payload(Ctx(conn), Branch())

    sql, args = next(c for c in conn.calls if "tenant_settings" in c[0])
    assert sql == "SELECT * FROM platform.tenant_settings WHERE tenant_id = $1"
    assert args == (TENANT,)
    assert out["default_vat_rate_pct"] == Decimal("7.5")
    assert (out["sale_line_decimals"], out["bill_total_decimals"]) == (1, 0)


@pytest.mark.asyncio
async def test_sync_sends_what_the_till_prints_about_the_shop():
    conn = Conn()

    assert (await sync_payload(Ctx(conn), Branch()))["shop"] == {
        "en": {"name": "Rahim Store", "header": ["12 Road", "BIN: 000123456-0101"], "payment": ["bKash: 01700"],
               "footer": ""},
        "bn": {"name": "Rahim Store", "header": ["12 Road", "বিআইএন: 000123456-0101"], "payment": ["বিকাশ: 01700"],
               "footer": "ধন্যবাদ"},
    }

    assert (await sync_payload(Ctx(conn), Branch()))["bangla_qr"] == "000201"

    conn.settings = None
    out = await sync_payload(Ctx(conn), Branch())
    assert out["default_vat_rate_pct"] is None
    assert out["bangla_qr"] == ""
    assert out["shop"]["en"] == {"name": "rahim", "header": [], "payment": [], "footer": ""}


@pytest.mark.asyncio
async def test_sync_sends_when_the_product_list_counts_as_old():
    out = await sync_payload(Ctx(Conn()), Branch())
    assert (out["catalog_note_hours"], out["catalog_warn_hours"]) == (2, 48)


@pytest.mark.asyncio
async def test_sync_sends_how_long_sales_stay_on_the_phone():
    assert (await sync_payload(Ctx(Conn()), Branch()))["phone_sale_days"] == 90


@pytest.mark.asyncio
async def test_the_till_gets_the_limit_for_the_buyers_number():
    assert (await sync_payload(Ctx(Conn()), Branch()))["buyer_number_from"] == Decimal("200000")


@pytest.mark.asyncio
@pytest.mark.parametrize("changed, asked", [([None], []), ([UUID(int=2), None, UUID(int=1)], [1, 2])])
async def test_sync_works_out_dues_only_for_changed_customers(monkeypatch, changed, asked):
    import routers.pos as pos

    async def one(conn, party, party_id):
        return {"id": party_id, "code": f"C{party_id.int}"}

    async def everyone(conn, party, order_by):
        raise AssertionError("dues of every customer were worked out")

    class Changed:
        async def fetch(self, sql, *args):
            return [{"id": i} for i in changed]

    monkeypatch.setattr(pos, "party_with_dues", one)
    monkeypatch.setattr(pos, "parties_with_dues", everyone)

    rows = await pos._sync_customers(Changed(), "2026-12-30")

    assert [r["id"].int for r in rows] == asked
