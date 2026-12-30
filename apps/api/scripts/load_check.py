"""How long sign-in, product search, a sale, a till sync and day end take under load.

Only for a local API on the scratch database. It writes sales and staff to the shop it is given:

    DATABASE_URL=.../shopper_verify python scripts/load_check.py --shop <subdomain>

The shop and its admin password are what scripts/seed_large.py printed. See docs/DEPLOY.md.
"""

from __future__ import annotations

import argparse
import asyncio
import math
import os
import random
import statistics
import time
from collections import defaultdict
from urllib.parse import urlsplit
from uuid import uuid4

import asyncpg
import httpx

LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}
PASSWORD = "load-check-password"


class Timings:
    def __init__(self) -> None:
        self.times: dict[str, list[float]] = defaultdict(list)
        self.errors: dict[str, list[str]] = defaultdict(list)

    async def call(self, name: str, request) -> httpx.Response | None:
        """The answer, or None after counting what went wrong."""
        started = time.perf_counter()
        try:
            answer = await request
        except httpx.HTTPError as error:
            self.errors[name].append(type(error).__name__)
            return None
        self.times[name].append(time.perf_counter() - started)
        if answer.status_code >= 300:
            self.errors[name].append(f"{answer.status_code} {answer.text[:200]}")
            return None
        return answer

    def summary(self) -> dict[str, dict]:
        out = {}
        for name in sorted(set(self.times) | set(self.errors)):
            times = sorted(self.times[name])
            out[name] = {
                "count": len(times),
                "median": statistics.median(times) if times else 0.0,
                "p95": times[math.ceil(len(times) * 0.95) - 1] if times else 0.0,
                "errors": self.errors[name],
            }
        return out


async def _sign_in(client: httpx.AsyncClient, timings: Timings, username: str, password: str) -> dict | None:
    answer = await timings.call("sign-in", client.post(
        "/v1/tenant/auth/login", json={"username": username, "password": password},
        headers={"Authorization": ""},
    ))
    return {"Authorization": f"Bearer {answer.json()['access_token']}"} if answer else None


async def _user(client, timings: Timings, username: str, since: dict, products: list[dict], rounds: int) -> None:
    headers = await _sign_in(client, timings, username, PASSWORD)
    if not headers:
        return
    for round_no in range(rounds):
        if round_no:
            headers = await _sign_in(client, timings, username, PASSWORD) or headers
        product = random.choice(products)
        await timings.call("product search", client.get(
            "/v1/tenant/products", params={"q": product["name_en"], "limit": 20}, headers=headers,
        ))
        line = {"product_id": product["id"], "description": product["name_en"], "qty": 1,
                "unit_price": product["sell_price"]}
        # A sale is the draft and its issue: two requests, timed one by one.
        draft = await timings.call("sale: draft", client.post(
            "/v1/tenant/invoices", json={"lines": [line]}, headers=headers,
        ))
        if draft:
            await timings.call("sale: issue", client.post(
                f"/v1/tenant/invoices/{draft.json()['id']}/issue", headers=headers,
            ))
        if since:
            await timings.call("sync", client.get("/v1/tenant/pos/sync", params=since, headers=headers))
        await timings.call("day end", client.get("/v1/tenant/shifts/day-end", headers=headers))


async def run(client: httpx.AsyncClient, admin: str, password: str, users: int, rounds: int) -> dict[str, dict]:
    """One level of load: `users` signed in at once, each doing every operation `rounds` times."""
    setup = Timings()
    headers = await _sign_in(client, setup, admin, password)
    if not headers:
        raise SystemExit(f"The shop's admin cannot sign in: {setup.errors['sign-in']}")
    listed = await client.get(
        "/v1/tenant/products", params={"sellable": "true", "limit": 100}, headers=headers,
    )
    listed.raise_for_status()
    products = [p for p in listed.json() if float(p["stock_quantity"] or 0) >= rounds]
    if not products:
        raise SystemExit("The shop has no product with a price and enough stock")
    # One account each: five tries at once on one account would be refused.
    names = [f"load-{uuid4().hex[:8]}" for _ in range(users)]
    for name in names:
        made = await client.post(
            "/v1/tenant/staff", json={"username": name, "password": PASSWORD, "role": "admin"},
            headers=headers,
        )
        made.raise_for_status()
    timings = Timings()
    # A phone downloads the whole shop once. Timed alone, so that it does not skew the day's work.
    full = await timings.call("full sync", client.get("/v1/tenant/pos/sync", headers=headers))
    since = {"since": full.json()["server_time"]} if full else {}
    await asyncio.gather(*(_user(client, timings, name, since, products, rounds) for name in names))
    return timings.summary()


async def _check_scratch_shop(dsn: str, shop: str) -> None:
    """A server that knows this scratch shop's random name and password is on the scratch database."""
    conn = await asyncpg.connect(dsn)
    try:
        if await conn.fetchval("SELECT current_database()") != "shopper_verify":
            raise SystemExit("load_check.py runs only against the scratch database shopper_verify")
        if not await conn.fetchval("SELECT 1 FROM platform.tenants WHERE subdomain = $1", shop):
            raise SystemExit(f"No shop {shop!r} in shopper_verify")
    finally:
        await conn.close()


async def main(args: argparse.Namespace) -> int:
    if urlsplit(args.url).hostname not in LOCAL_HOSTS:
        raise SystemExit("load_check.py runs only against a local server")
    await _check_scratch_shop(os.environ["DATABASE_URL"], args.shop)
    failed = False
    for users in args.users:
        async with httpx.AsyncClient(
            base_url=args.url, headers={"Host": f"{args.shop}.localhost"}, timeout=120,
            limits=httpx.Limits(max_connections=users),
        ) as client:
            results = await run(client, args.admin, args.password, users, args.rounds)
        print(f"\n{users} users, {args.rounds} rounds\n{'operation':<16}{'count':>6}{'median s':>10}{'p95 s':>9}{'errors':>8}")
        for name, row in results.items():
            print(f"{name:<16}{row['count']:>6}{row['median']:>10.3f}{row['p95']:>9.3f}{len(row['errors']):>8}")
            for error in sorted(set(row["errors"]))[:3]:
                failed = True
                print(f"    {error}")
    return 1 if failed else 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--shop", required=True, help="the shop's subdomain")
    parser.add_argument("--admin", default="admin")
    parser.add_argument("--password", default="password-e2e")
    parser.add_argument("--users", type=int, nargs="+", default=[1, 10, 50])
    parser.add_argument("--rounds", type=int, default=5)
    raise SystemExit(asyncio.run(main(parser.parse_args())))
