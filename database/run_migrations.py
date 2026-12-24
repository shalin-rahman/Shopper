#!/usr/bin/env python3
"""
Apply database/migrations/*.sql once each, recorded in platform.schema_migrations: first to the
shared database, then to every shop's own database named in platform.tenants.

Requires `psql` on PATH and MIGRATE_DATABASE_URL (or DATABASE_URL), e.g.:
  postgresql://shopper_migrate:SECRET@localhost:5432/shopper

Docker (no local psql):
  docker compose cp database/migrations postgres:/tmp/migrations
  docker compose exec -T postgres psql -U shopper -d shopper -f /tmp/migrations/002_tenant_settings.sql
Or mount ./database/migrations and re-run 002 manually if idempotent.
"""

from __future__ import annotations

import asyncio
import re
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

from pydantic_settings import BaseSettings, SettingsConfigDict

_SAFE_VER = re.compile(r"^[\w][\w.-]*\.sql$")

ROOT = Path(__file__).resolve().parent
MIGRATIONS = ROOT / "migrations"


class MigrationSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(ROOT.parent / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    migrate_database_url: str | None = None
    database_url: str | None = None


def _dsn() -> str:
    settings = MigrationSettings()
    dsn = (settings.migrate_database_url or settings.database_url or "").strip()
    if not dsn:
        print("Set MIGRATE_DATABASE_URL or DATABASE_URL (migrate-capable role).", file=sys.stderr)
        sys.exit(1)
    if "+asyncpg" in dsn:
        dsn = dsn.replace("postgresql+asyncpg://", "postgresql://", 1)
    return dsn


OWN_DATABASES = (
    "SELECT DISTINCT dedicated_database_name FROM platform.tenants "
    "WHERE dedicated_database_name IS NOT NULL ORDER BY 1"
)


def _with_database(dsn: str, name: str) -> str:
    return urlunsplit(urlsplit(dsn)._replace(path=f"/{name}"))


def _own_databases(dsn: str) -> list[str]:
    if shutil.which("psql") is None:
        return asyncio.run(_own_databases_with_asyncpg(dsn))
    r = subprocess.run(
        ["psql", dsn, "-v", "ON_ERROR_STOP=1", "-tAc", OWN_DATABASES], capture_output=True, text=True
    )
    if r.returncode != 0:
        print(r.stderr, file=sys.stderr)
        sys.exit(r.returncode)
    return r.stdout.split()


async def _own_databases_with_asyncpg(dsn: str) -> list[str]:
    import asyncpg

    conn = await asyncpg.connect(dsn)
    try:
        return [r[0] for r in await conn.fetch(OWN_DATABASES)]
    finally:
        await conn.close()


def _psql(args: list[str]) -> None:
    r = subprocess.run(["psql", *args], capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stdout, r.stderr, sep="\n", file=sys.stderr)
        sys.exit(r.returncode)


def _applied(dsn: str, version: str) -> bool:
    if not _SAFE_VER.match(version):
        raise ValueError(f"unsafe migration filename: {version!r}")
    r = subprocess.run(
        [
            "psql",
            dsn,
            "-v",
            "ON_ERROR_STOP=1",
            "-tAc",
            f"SELECT 1 FROM platform.schema_migrations WHERE version = '{version}'",
        ],
        capture_output=True,
        text=True,
    )
    if r.returncode != 0:
        print(r.stderr, file=sys.stderr)
        sys.exit(r.returncode)
    return r.stdout.strip() == "1"


async def _run_with_asyncpg(dsn: str, files: list[Path]) -> None:
    import asyncpg

    conn = await asyncpg.connect(dsn)
    try:
        await conn.execute(
            """
            CREATE TABLE IF NOT EXISTS platform.schema_migrations (
                version TEXT PRIMARY KEY,
                applied_at TIMESTAMPTZ NOT NULL DEFAULT now()
            );
            """
        )
        for path in files:
            version = path.name
            if not _SAFE_VER.match(version):
                raise ValueError(f"unsafe migration filename: {version!r}")
            already = await conn.fetchval(
                "SELECT 1 FROM platform.schema_migrations WHERE version = $1",
                version,
            )
            if already:
                print(f"skip {version} (already applied)")
                continue
            print(f"apply {version}")
            await conn.execute(path.read_text(encoding="utf-8"))
            await conn.execute(
                "INSERT INTO platform.schema_migrations (version) VALUES ($1) ON CONFLICT DO NOTHING",
                version,
            )
    finally:
        await conn.close()
    print("migrations: done")


def main() -> None:
    dsn = _dsn()
    files = sorted(MIGRATIONS.glob("*.sql"))
    if not files:
        print("No migrations in database/migrations/")
        return

    _migrate(dsn, files)
    for name in _own_databases(dsn):
        print(f"database {name}")
        _migrate(_with_database(dsn, name), files)


def _migrate(dsn: str, files: list[Path]) -> None:
    if shutil.which("psql") is None:
        asyncio.run(_run_with_asyncpg(dsn, files))
        return

    _psql(
        [
            dsn,
            "-v",
            "ON_ERROR_STOP=1",
            "-c",
            """
            CREATE TABLE IF NOT EXISTS platform.schema_migrations (
                version TEXT PRIMARY KEY,
                applied_at TIMESTAMPTZ NOT NULL DEFAULT now()
            );
            """,
        ]
    )
    for path in files:
        version = path.name
        if _applied(dsn, version):
            print(f"skip {version} (already applied)")
            continue
        print(f"apply {version}")
        _psql([dsn, "-v", "ON_ERROR_STOP=1", "-f", str(path)])
        _psql(
            [
                dsn,
                "-v",
                "ON_ERROR_STOP=1",
                "-c",
                f"INSERT INTO platform.schema_migrations (version) VALUES ('{version}')",
            ]
        )
    print("migrations: done")


if __name__ == "__main__":
    main()
