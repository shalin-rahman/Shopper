"""Giving a shop its own database: finding the schema files, and clear refusals."""

from contextlib import asynccontextmanager
from types import SimpleNamespace
from uuid import UUID

import asyncpg
import pytest
from fastapi import HTTPException

from routers.admin import ProvisionDedicatedDBBody, provision_dedicated_db
from services import migration_service

TENANT_ID = UUID("44444444-4444-4444-8444-444444444444")


@pytest.mark.parametrize("code_dir", ["app", "srv/apps/api"])
def test_schema_files_are_found_in_each_image_layout(tmp_path, monkeypatch, code_dir):
    # Compose: /app/services with /app/database. Render: /srv/apps/api with /srv/database.
    service = tmp_path / code_dir / "services" / "migration_service.py"
    database = tmp_path / code_dir.split("/")[0] / "database"
    (database / "init").mkdir(parents=True)
    (database / "init" / "01_schema_rls.sql").write_text("SELECT 1;")
    monkeypatch.setattr(migration_service, "__file__", str(service))
    assert migration_service.find_database_dir() == database.resolve()


def test_a_shallow_folder_without_schema_files_gives_none(monkeypatch):
    # parents[3] raised IndexError here.
    monkeypatch.setattr(migration_service, "__file__", "/no-such-app/services/migration_service.py")
    assert migration_service.find_database_dir() is None


class FakeConn:
    def __init__(self, create_error=None, status="suspended", own_db=None, in_use=False):
        self.create_error = create_error
        self.tenant = {"id": TENANT_ID, "status": status, "dedicated_database_name": own_db}
        self.in_use = in_use
        self.executed = []

    async def fetchrow(self, sql, *args):
        return self.tenant

    async def fetchval(self, sql, *args):
        return self.in_use

    async def execute(self, sql, *args):
        self.executed.append(sql)
        if self.create_error and sql.startswith("CREATE DATABASE"):
            raise self.create_error


def _provision(conn):
    @asynccontextmanager
    async def acquire():
        yield conn

    state = SimpleNamespace(migrate_pool=SimpleNamespace(acquire=acquire))
    request = SimpleNamespace(app=SimpleNamespace(state=state))
    body = ProvisionDedicatedDBBody(tenant_id=TENANT_ID, database_name="tenant_demo")
    return provision_dedicated_db(request, body, None)


async def test_missing_schema_files_create_no_database(monkeypatch):
    monkeypatch.setattr(migration_service, "find_database_dir", lambda: None)
    conn = FakeConn()
    with pytest.raises(HTTPException) as exc:
        await _provision(conn)
    assert exc.value.status_code == 503
    assert conn.executed == []


async def test_a_role_that_may_not_create_databases_is_told_so(tmp_path, monkeypatch):
    monkeypatch.setattr(migration_service, "find_database_dir", lambda: tmp_path)
    conn = FakeConn(asyncpg.exceptions.InsufficientPrivilegeError("permission denied"))
    with pytest.raises(HTTPException) as exc:
        await _provision(conn)
    assert exc.value.status_code == 503
    assert "may not create databases" in exc.value.detail
    assert len(conn.executed) == 1  # the shop still points at the shared database


@pytest.mark.parametrize(
    "conn",
    [
        FakeConn(status="active"),
        FakeConn(status="trialing"),
        FakeConn(status="past_due"),
        FakeConn(own_db="tenant_old"),
        FakeConn(in_use=True),
    ],
)
async def test_a_working_shop_or_a_used_database_is_refused(conn):
    with pytest.raises(HTTPException) as exc:
        await _provision(conn)
    assert exc.value.status_code == 409
    assert conn.executed == []
