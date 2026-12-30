"""Start Shopper in one container on Render, with the database on Neon.

1. Work out the API settings from OWNER_DATABASE_URL and Render's variables.
2. Create the schema on an empty database, then apply new migrations.
3. Run the API and nginx, and stop the container when either of them stops.
"""

from __future__ import annotations

import asyncio
import os
import signal
import subprocess
import sys
from pathlib import Path
from urllib.parse import parse_qsl, quote, unquote, urlencode, urlsplit, urlunsplit

DATABASE_DIR = Path(__file__).resolve().parents[1] / "database"
NGINX_TEMPLATE = Path(__file__).with_name("nginx.conf")
MIGRATION_LOCK = 7_204_301  # any fixed number: one container migrates at a time


def direct_url(url: str) -> str:
    """Neon's URL in a form asyncpg can use, on the direct (not pooled) host.

    The API keeps its own pool, and the migration lock needs a real session, which
    Neon's transaction pooler does not give. asyncpg would send channel_binding to
    the server as a setting, and the server refuses it.
    """
    parts = urlsplit(url.strip().replace("postgresql+asyncpg://", "postgresql://", 1))
    if parts.scheme not in ("postgresql", "postgres") or not parts.hostname:
        raise SystemExit("OWNER_DATABASE_URL must be a postgresql:// connection string")
    userinfo, _, host = parts.netloc.rpartition("@")
    name, dot, rest = host.partition(".")
    host = name.removesuffix("-pooler") + dot + rest
    query = urlencode([(k, v) for k, v in parse_qsl(parts.query) if k != "channel_binding"])
    return urlunsplit(("postgresql", f"{userinfo}@{host}", parts.path, query, ""))


def role_url(owner_url: str, role: str, password: str) -> str:
    parts = urlsplit(owner_url)
    host = parts.netloc.rpartition("@")[2]
    return urlunsplit(parts._replace(netloc=f"{role}:{quote(password, safe='')}@{host}"))


def api_env(env: dict[str, str]) -> dict[str, str]:
    """The API's environment. The owner's URL is left out: the API must not hold it."""

    def need(name: str) -> str:
        value = env.get(name, "").strip()
        if not value:
            raise SystemExit(f"Set {name} in the Render dashboard")
        return value

    owner = direct_url(need("OWNER_DATABASE_URL"))
    if unquote(urlsplit(owner).username or "") in ("shopper_app", "shopper_migrate"):
        raise SystemExit("OWNER_DATABASE_URL must be the database owner (neondb_owner on Neon)")
    # Checked before the migrations; the API itself checks what is in them.
    need("SUPERUSER_USERNAME")
    need("SUPERUSER_PASSWORD_HASH")
    out = {k: v for k, v in env.items() if k != "OWNER_DATABASE_URL"}
    out["DATABASE_URL"] = role_url(owner, "shopper_app", need("SHOPPER_APP_PASSWORD"))
    out["MIGRATE_DATABASE_URL"] = role_url(owner, "shopper_migrate", need("SHOPPER_MIGRATE_PASSWORD"))
    # Without an own domain the one shop is the service name: my-shop.onrender.com.
    if not env.get("PLATFORM_ROOT_DOMAIN", "").strip():
        out["PLATFORM_ROOT_DOMAIN"] = env.get("RENDER_EXTERNAL_HOSTNAME", "").partition(".")[2]
    root = out["PLATFORM_ROOT_DOMAIN"].strip()
    if root and not env.get("STOREFRONT_PUBLIC_BASE_URL", "").strip():
        out["STOREFRONT_PUBLIC_BASE_URL"] = f"https://{root}"
    out["ALLOW_TENANT_OVERRIDE"] = "false"
    return out


async def prepare_database(owner_url: str, app_password: str, migrate_password: str) -> None:
    import asyncpg

    sys.path.insert(0, str(DATABASE_DIR))
    from run_migrations import MIGRATIONS, _run_with_asyncpg

    conn = await asyncpg.connect(owner_url)
    try:
        await conn.execute("SELECT pg_advisory_lock($1)", MIGRATION_LOCK)
        has_schema = await conn.fetchval("SELECT to_regclass('platform.tenants') IS NOT NULL")
        has_record = await conn.fetchval("SELECT to_regclass('platform.schema_migrations') IS NOT NULL")
        if has_schema and not has_record:
            raise SystemExit(
                "This database has Shopper tables but no record of its migrations. "
                "Use a new, empty Neon database."
            )
        if not has_schema:
            print("database: create the base schema", flush=True)
            # One transaction with the record table, so a stopped first start can run again.
            async with conn.transaction():
                await conn.execute((DATABASE_DIR / "init" / "01_schema_rls.sql").read_text(encoding="utf-8"))
                await conn.execute(
                    "CREATE TABLE platform.schema_migrations "
                    "(version TEXT PRIMARY KEY, applied_at TIMESTAMPTZ NOT NULL DEFAULT now())"
                )

        # shopper_app must stay under row-level security, or shops could see each other.
        # A role made in the Neon console joins neon_superuser; one made here does not.
        unsafe = await conn.fetchval(
            """
            SELECT r.rolsuper OR r.rolbypassrls OR EXISTS (
                SELECT 1 FROM pg_auth_members m WHERE m.member = r.oid)
            FROM pg_roles r WHERE r.rolname = 'shopper_app'
            """
        )
        if unsafe is not False:
            raise SystemExit("Role shopper_app is missing or has extra rights. Drop it and start again.")

        for role, password in (("shopper_app", app_password), ("shopper_migrate", migrate_password)):
            await conn.execute(
                await conn.fetchval("SELECT format('ALTER ROLE %I PASSWORD %L', $1::text, $2::text)", role, password)
            )
        await _run_with_asyncpg(owner_url, sorted(MIGRATIONS.glob("*.sql")))
    finally:
        await conn.close()


def nginx_conf(template: str, env: dict[str, str]) -> str:
    """The gateway's configuration with the port and the request limits filled in."""
    rates = {}
    for name, default in (("API_RATE_PER_SECOND", "30"), ("LOGIN_RATE_PER_MINUTE", "10")):
        value = (env.get(name) or "").strip() or default
        if not (value.isascii() and value.isdigit() and int(value) > 0):
            raise SystemExit(f"{name} must be a whole number above 0, not {value!r}")
        rates[name] = value
    return (
        template.replace("__PORT__", str(int(env.get("PORT") or 10000)))
        .replace("__API_RATE__", rates["API_RATE_PER_SECOND"])
        .replace("__LOGIN_RATE__", rates["LOGIN_RATE_PER_MINUTE"])
    )


def workers(env: dict[str, str]) -> str:
    """How many API processes to run. DEPLOY.md: workers times pool must fit the database."""
    value = (env.get("WEB_CONCURRENCY") or "").strip() or "1"
    if not (value.isascii() and value.isdigit() and 1 <= int(value) <= 16):
        raise SystemExit(f"WEB_CONCURRENCY must be a whole number from 1 to 16, not {value!r}")
    return str(int(value))


def main() -> int:
    env = dict(os.environ)
    child_env = api_env(env)
    # Before the migrations, so a bad limit stops the start at once.
    gateway = nginx_conf(NGINX_TEMPLATE.read_text(encoding="utf-8"), env)
    count = workers(env)
    asyncio.run(
        prepare_database(
            direct_url(env["OWNER_DATABASE_URL"]),
            env["SHOPPER_APP_PASSWORD"].strip(),
            env["SHOPPER_MIGRATE_PASSWORD"].strip(),
        )
    )

    conf = Path("/tmp/nginx.conf")
    conf.write_text(gateway, encoding="utf-8")

    children = [
        subprocess.Popen(["uvicorn", "main:app", "--host", "127.0.0.1", "--port", "8000", "--no-access-log", "--workers", count], env=child_env),
        subprocess.Popen(["nginx", "-e", "/dev/stderr", "-c", str(conf), "-g", "daemon off;"], env={"PATH": env.get("PATH", "")}),
    ]
    stopping = False

    def stop(*_: object) -> None:
        nonlocal stopping
        stopping = True
        for child in children:
            if child.returncode is None:
                child.terminate()

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    os.wait()
    asked = stopping
    stop()
    for child in children:
        try:
            child.wait(timeout=20)
        except subprocess.TimeoutExpired:
            child.kill()
    return 0 if asked else 1


if __name__ == "__main__":
    sys.exit(main())
