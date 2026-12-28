from contextlib import asynccontextmanager
from types import SimpleNamespace
from uuid import UUID

import pytest
from fastapi import HTTPException

from routers.admin import DeleteTenantBody, delete_tenant
from services.tenant_delete import child_first_tables

TENANT_ID = UUID("44444444-4444-4444-8444-444444444444")


class FakeConn:
    def __init__(self, tenant=None, tables=(), edges=()):
        self.tenant = tenant
        self.tables = list(tables)
        self.edges = list(edges)
        self.executed = []
        self.in_transaction = False
        self.fetchrow_sql = []

    async def fetchrow(self, sql, *args):
        self.fetchrow_sql.append(sql)
        return self.tenant

    async def fetch(self, sql, *args):
        if "information_schema.columns" in sql:
            return [{"table_name": t} for t in self.tables]
        return [{"child": c, "parent": p} for c, p in self.edges]

    async def execute(self, sql, *args):
        assert self.in_transaction, "deletes must run in one transaction"
        self.executed.append((sql, args))

    @asynccontextmanager
    async def transaction(self):
        self.in_transaction = True
        yield
        self.in_transaction = False


class FakePool:
    def __init__(self, conn):
        self.conn = conn

    @asynccontextmanager
    async def acquire(self):
        yield self.conn


def _call(conn, confirm="demo"):
    request = SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace(migrate_pool=FakePool(conn))))
    return delete_tenant(request, TENANT_ID, DeleteTenantBody(confirm=confirm), "shalin")


async def test_unknown_shop_is_404():
    conn = FakeConn(tenant=None)
    with pytest.raises(HTTPException) as exc:
        await _call(conn)
    assert exc.value.status_code == 404
    assert conn.executed == []


async def test_wrong_confirm_is_400_and_deletes_nothing():
    conn = FakeConn(tenant={"subdomain": "demo", "status": "suspended"})
    with pytest.raises(HTTPException) as exc:
        await _call(conn, confirm="dem")
    assert exc.value.status_code == 400
    assert conn.executed == []


async def test_active_shop_is_409():
    conn = FakeConn(tenant={"subdomain": "demo", "status": "active"})
    with pytest.raises(HTTPException) as exc:
        await _call(conn)
    assert exc.value.status_code == 409
    assert conn.executed == []


async def test_suspended_shop_is_deleted_children_first():
    conn = FakeConn(
        tenant={"subdomain": "demo", "status": "suspended"},
        tables=["invoices", "invoice_lines", "products"],
        edges=[("invoice_lines", "invoices"), ("invoice_lines", "products")],
    )
    result = await _call(conn, confirm="  DEMO ")

    assert result == {"status": "deleted", "subdomain": "demo"}
    assert "FOR NO KEY UPDATE" in conn.fetchrow_sql[0]
    all_sql = [sql for sql, _ in conn.executed]
    record = next(i for i, s in enumerate(all_sql) if s.startswith("INSERT INTO platform.tenant_deletions"))
    first_delete = next(i for i, s in enumerate(all_sql) if s.startswith("DELETE"))
    assert record < first_delete
    assert conn.executed[record][1] == (TENANT_ID, "demo", "suspended", "shalin")
    deletes = [(sql, args) for sql, args in conn.executed if sql.startswith("DELETE")]
    sqls = [sql for sql, _ in deletes]
    assert sqls[0] == "DELETE FROM tenant_data.invoice_lines WHERE tenant_id = $1"
    assert sqls.index("DELETE FROM tenant_data.audit_log WHERE tenant_id = $1") == 3
    assert sqls[-1] == "DELETE FROM platform.tenants WHERE id = $1"
    assert all(args == (TENANT_ID,) for _, args in deletes)


async def test_shop_with_own_database_is_409():
    conn = FakeConn(
        tenant={"subdomain": "demo", "status": "suspended", "dedicated_database_name": "tenant_demo"}
    )
    with pytest.raises(HTTPException) as exc:
        await _call(conn)
    assert exc.value.status_code == 409
    assert conn.executed == []


async def test_child_first_tables_rejects_a_cycle():
    conn = FakeConn(tables=["a", "b"], edges=[("a", "b"), ("b", "a")])
    with pytest.raises(RuntimeError):
        await child_first_tables(conn)
