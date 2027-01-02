from contextlib import asynccontextmanager
from decimal import Decimal
from uuid import UUID

import pytest
from fastapi import HTTPException

from core.dependencies import BranchChoice
from routers.inventory import (
    StockAdjustRequest,
    StockReceiveRequest,
    stock_adjust,
    stock_receive,
)
from tests.unit.ledger_fake import LedgerFake
from tests.unit.stock_fake import MAIN_BRANCH, StockLevels

PRODUCT = UUID("00000000-0000-0000-0000-000000000001")


class _FakeConnection:
    def __init__(self, stock_quantity: Decimal = Decimal("5")):
        self.stock = StockLevels({PRODUCT: stock_quantity})
        self.movements = []
        self.ledger = LedgerFake()
        self.product_id = PRODUCT

    @property
    def stock_quantity(self):
        return self.stock.at(PRODUCT)

    async def fetchrow(self, query, *args):
        if "FROM tenant_data.products" in query:
            return {"id": self.product_id, "unit": "pcs", "has_serials": False}
        if "INSERT INTO tenant_data.stock_transactions" in query:
            self.movements.append(args)
            return {"id": UUID(int=7), "branch_id": args[1], "transaction_type": args[3], "quantity": args[4],
                    "unit_cost": args[5]}
        raise AssertionError(f"Unexpected query: {query}")

    async def fetch(self, query, *args):
        if "serial_numbers" in query or "AND has_serials" in query:  # no product here has serial numbers
            return []
        return await self.ledger.fetch(query, *args)

    async def fetchval(self, query, *args):
        if "serial_numbers" in query or "AND has_serials" in query:  # no product here has serial numbers
            return None
        assert self.stock.handles(query), query
        return await self.stock.fetchval(query, *args)

    async def execute(self, query, *args):
        if LedgerFake.handles(query):
            return await self.ledger.execute(query, *args)
        assert self.stock.handles(query), query
        return await self.stock.execute(query, *args)


class _FakeTenantContext:
    tenant_id = UUID("00000000-0000-0000-0000-000000000010")

    def __init__(self, connection):
        self.connection = connection

    @asynccontextmanager
    async def transaction(self):
        yield self.connection


@pytest.mark.asyncio
async def test_stock_receive_records_tenant_movement_and_updates_quantity():
    connection = _FakeConnection()
    result = await stock_receive(
        _FakeTenantContext(connection),
        StockReceiveRequest(sku="SKU-1", qty=Decimal("3"), unit_cost=Decimal("4")),
        {"uid": UUID(int=3)},
        BranchChoice(None),
    )

    assert result["status"] == "recorded"
    assert connection.stock_quantity == Decimal("8")
    assert connection.movements[0][0] == UUID("00000000-0000-0000-0000-000000000010")
    assert connection.movements[0][1:5] == (MAIN_BRANCH, PRODUCT, "in", Decimal("3"))
    # No word on who paid: the owner did (D14).
    assert connection.ledger.lines() == [("1200", 12, 0, MAIN_BRANCH), ("3000", 0, 12, MAIN_BRANCH)]


@pytest.mark.asyncio
async def test_stock_adjustment_rejects_quantity_above_available_stock():
    connection = _FakeConnection(stock_quantity=Decimal("2"))

    with pytest.raises(HTTPException) as exc:
        await stock_adjust(
            _FakeTenantContext(connection),
            StockAdjustRequest(sku="SKU-1", qty=Decimal("3")),
            {"uid": UUID(int=3)},
            BranchChoice(None),
        )

    assert exc.value.status_code == 409
    assert connection.movements == []
    assert connection.stock_quantity == Decimal("2")
