"""Encrypt the gateway secrets that were saved before SECRETS_KEY. Safe to run again (D36).

From apps/api, with MIGRATE_DATABASE_URL and SECRETS_KEY set: python scripts/encrypt_secrets.py [--shop <subdomain>]
It prints shop codes and counts, never a value.
Exit code: 0 done, 1 a shop holds a value of another key and was left as it is, 2 not everything could be done.
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

import asyncpg

if str(API_DIR := Path(__file__).resolve().parents[1]) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from core.config import get_settings  # noqa: E402
from services import secrets_box  # noqa: E402
from services.migration_service import _target_admin_dsn  # noqa: E402

_COLUMNS = ", ".join(secrets_box.SECRET_COLUMNS)


async def _shop(conn: asyncpg.Connection, shop: asyncpg.Record, key: str) -> int:
    async with conn.transaction():
        await conn.execute("SELECT set_config('app.tenant_id', $1, true)", str(shop["id"]))
        await conn.execute("SELECT set_config('app.changed_by', 'encrypt_secrets', true)")
        row = await conn.fetchrow(
            f"SELECT {_COLUMNS} FROM platform.tenant_settings WHERE tenant_id = $1 FOR NO KEY UPDATE", shop["id"]
        )
        plain = {}
        for column, value in dict(row or {}).items():
            if not value:
                continue
            if value.startswith(secrets_box.PREFIX):
                secrets_box.reveal(value, key)  # one shop, one key
            else:
                plain[column] = secrets_box.seal(value, key)
        if plain:
            parts = ", ".join(f"{column} = ${index}" for index, column in enumerate(plain, start=1))
            await conn.execute(
                f"UPDATE platform.tenant_settings SET {parts} WHERE tenant_id = ${len(plain) + 1}",
                *plain.values(), shop["id"],
            )
    return len(plain)


async def run(only: str | None) -> int:
    settings = get_settings()
    dsn = (settings.migrate_database_url or "").strip()
    if not dsn:
        print("Set MIGRATE_DATABASE_URL", file=sys.stderr)
        return 2
    key = settings.secrets_key
    try:
        secrets_box.seal("", key)
    except secrets_box.SecretUnreadable as exc:
        print(exc, file=sys.stderr)
        return 2

    status = changed = 0
    conn = await asyncpg.connect(settings.normalize_dsn(dsn), timeout=30)
    try:
        shops = await conn.fetch(
            "SELECT id, subdomain, dedicated_database_name AS own FROM platform.tenants"
            " WHERE $1::text IS NULL OR subdomain = $1 ORDER BY subdomain", only)
        if only and not shops:
            print(f"There is no shop {only}", file=sys.stderr)
            return 2
        for shop in shops:
            # A moved shop leaves its old settings in the shared database: both copies are encrypted.
            for own in (None, shop["own"]) if shop["own"] else (None,):
                name = f"{shop['subdomain']} ({'own' if own else 'shared'} database)" if shop["own"] else shop["subdomain"]
                try:
                    if own:
                        other = await asyncpg.connect(_target_admin_dsn(own), timeout=30)
                        try:
                            count = await _shop(other, shop, key)
                        finally:
                            await other.close()
                    else:
                        count = await _shop(conn, shop, key)
                except secrets_box.SecretUnreadable as exc:
                    print(f"{name}: left as it is. {exc}", file=sys.stderr)
                    status = max(status, 1)
                except Exception as exc:
                    # Not the message: a database error can quote the values.
                    print(f"{name}: not done ({type(exc).__name__})", file=sys.stderr)
                    status = 2
                else:
                    changed += count
                    if count:
                        print(f"{name}: {count} encrypted")
    finally:
        await conn.close()
    print(f"Shops read: {len(shops)}, values encrypted: {changed}")
    return status


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--shop", help="only this shop (subdomain)")
    args = parser.parse_args()
    try:
        return asyncio.run(run(args.shop))
    except Exception as exc:
        print(f"Not done ({type(exc).__name__})", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
