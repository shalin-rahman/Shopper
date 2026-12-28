"""Opening balances: migration 051 on a shop with history, and the money the owner enters."""

from __future__ import annotations

import asyncio
import os
from datetime import timedelta
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

import pytest

from core.clock import shop_today
from routers.auth import pwd_context
from tests.integration.test_invoice_money import INVOICES, _collect, _customer, _invoice
from tests.integration.test_invoice_money import _pay as _pay_invoice
from tests.integration.test_ledger_purchases import _check_sources, _pay
from tests.integration.test_ledger_sales import _balance, _check_books, _count, _issued, _journals, _owed
from tests.integration.test_pos_e2e import live_settings  # noqa: F401
from tests.integration.test_repeated_requests import _made, _received_po, _supplier
from tests.integration.test_sale_integrity import _product, shop  # noqa: F401

pytestmark = pytest.mark.skipif(
    not (
        os.getenv("INTEGRATION_TEST") == "1"
        and os.getenv("MIGRATE_DATABASE_URL")
        and os.getenv("DATABASE_URL")
    ),
    reason="Set INTEGRATION_TEST=1, MIGRATE_DATABASE_URL and DATABASE_URL to run the opening balance checks",
)

T = "/v1/tenant"
D = Decimal
MIGRATION = Path(__file__).resolve().parents[4] / "database" / "migrations" / "051_opening_balances.sql"


async def _migrate(db):
    await db.execute(MIGRATION.read_text(encoding="utf-8"))


async def _forget_the_ledger(db, tenant):
    """Leave the shop as it was before 049: its records without a ledger."""
    await db.execute("DELETE FROM tenant_data.ledger_entries WHERE tenant_id = $1", tenant)
    await db.execute("UPDATE tenant_data.accounts SET current_balance = 0 WHERE tenant_id = $1", tenant)


async def _old_line(db, tenant, code, debit=0, credit=0, days_ago=30):
    await db.execute(
        "INSERT INTO tenant_data.ledger_entries (tenant_id, account_code, debit, credit, entry_date, reference_type)"
        " VALUES ($1, $2, $3, $4, $5, 'collection')",
        tenant, code, D(debit), D(credit), shop_today() - timedelta(days=days_ago))


async def _total(db, tenant):
    return await db.fetchval(
        "SELECT COALESCE(SUM(debit - credit), 0) FROM tenant_data.ledger_entries WHERE tenant_id = $1", tenant)


async def _open(client, expected=200, **body):
    done = await client.post(f"{T}/accounts/opening", json=body)
    assert done.status_code == expected, done.text
    return done.json()


async def _shop_with_history(client, db, tenant):
    """Sales, dues, a collection without an invoice, purchases and an advance to a supplier."""
    product, supplier, customer = await _product(client), await _supplier(client), await _customer(client, "C1")
    due = await _invoice(client, product, qty="3", customer=customer)
    assert (await _pay_invoice(client, due["id"], "50")).status_code == 201
    assert (await _collect(client, customer, due["id"], "20")).status_code == 201
    await _invoice(client, product, issue=False)
    cancelled = await _issued(client, product)
    assert (await client.post(f"{INVOICES}/{cancelled}/cancel")).status_code == 200
    # Collections from before S3 named no invoice.
    await db.execute(
        "INSERT INTO tenant_data.customer_collections (tenant_id, customer_id, amount, payment_method)"
        " VALUES ($1, $2, 30, 'cash')", tenant, customer)
    po = await _received_po(client, supplier, product)
    await _pay(client, supplier, "120", po)
    await _pay(client, supplier, "700", is_advance=True)
    await _forget_the_ledger(db, tenant)


async def test_a_shop_with_history_gets_one_opening_entry(shop):  # noqa: F811
    client, db, tenant = shop
    await _shop_with_history(client, db, tenant)
    # What the old version wrote: a whole expense, and only the credit of two collections.
    await _old_line(db, tenant, "5001", debit=10)
    await _old_line(db, tenant, "1000", credit=10)
    await _old_line(db, tenant, "1100", credit=20)
    await _old_line(db, tenant, "1100", credit=30, days_ago=5)

    await _migrate(db)

    # 300 sold, less 50 paid, 20 collected and 30 not yet applied. 500 bought, less 820 paid.
    # Stock is 1000 - 3 + 10 pieces at 50.
    assert await _balance(db, tenant, "1100") == await _owed(db, tenant) == 200
    assert await _balance(db, tenant, "2100") == 320
    assert await _balance(db, tenant, "1200") == 50350
    await _check_sources(db, tenant)
    assert await _total(db, tenant) == 0
    assert await _journals(db, tenant, "opening") == [
        {"1100": D("250"), "1200": D("50350"), "2100": D("320"), "3000": D("-50920")}]
    line = await db.fetchrow(
        "SELECT l.entry_date, b.is_main FROM tenant_data.ledger_entries l JOIN tenant_data.branches b"
        " ON b.id = l.branch_id WHERE l.tenant_id = $1 AND l.reference_type = 'opening' LIMIT 1", tenant)
    assert line["entry_date"] == shop_today() and line["is_main"]
    # Each old day balances by itself, so a report on an earlier date does too.
    assert await db.fetch(
        "SELECT entry_date FROM tenant_data.ledger_entries WHERE tenant_id = $1"
        " GROUP BY entry_date HAVING SUM(debit) <> SUM(credit)", tenant) == []

    before = await _count(db, tenant)
    await _migrate(db)
    assert await _count(db, tenant) == before

    # The shop goes on selling, and the books still follow the records.
    await _invoice(client, (await client.get(f"{T}/products")).json()[0]["id"])
    assert await _balance(db, tenant, "1100") == await _owed(db, tenant) == 300
    await _check_sources(db, tenant)


@pytest.mark.parametrize("on_cancelled_invoice", [False, True])
async def test_an_old_advance_is_opened_so_its_refund_leaves_nothing(shop, on_cancelled_invoice):  # noqa: F811
    client, db, tenant = shop
    invoice = None
    if on_cancelled_invoice:
        invoice = await _issued(client, await _product(client))
        assert (await client.post(f"{INVOICES}/{invoice}/cancel")).status_code == 200
    kinds = [("BDT", "completed"), ("BDT", "pending")] + ([] if invoice else [("USD", "completed")])
    for currency, status in kinds:
        await db.execute(
            "INSERT INTO tenant_data.payments (tenant_id, gateway, amount, currency, status, order_id, invoice_id)"
            " VALUES ($1, 'bkash', 205, $2, $3, $4, $5)", tenant, currency, status, uuid4().hex, invoice)
    await _forget_the_ledger(db, tenant)
    await _migrate(db)
    assert await _balance(db, tenant, "2300") == -205
    assert await _balance(db, tenant, "1100") == 0

    payment = await db.fetchval(
        "SELECT id FROM tenant_data.payments WHERE tenant_id = $1 AND status = 'completed' AND currency = 'BDT'", tenant)
    refund = await client.post(f"{T}/payments/{payment}/refunds", json={"amount": "205"})
    assert refund.status_code in (200, 201), refund.text
    assert await _balance(db, tenant, "2300") == 0
    await _check_books(db, tenant)


async def test_a_shop_whose_books_are_whole_gets_no_opening_entry(shop):  # noqa: F811
    client, db, tenant = shop
    await _migrate(db)
    assert await _count(db, tenant) == 0
    await _issued(client, await _product(client))
    before = await _count(db, tenant)
    await _migrate(db)
    assert await _count(db, tenant) == before


async def test_the_migration_repairs_a_stored_balance(shop):  # noqa: F811
    client, db, tenant = shop
    await _product(client)
    await db.execute("UPDATE tenant_data.accounts SET current_balance = 7 WHERE tenant_id = $1", tenant)
    await _migrate(db)
    await _check_books(db, tenant)


async def test_the_owner_enters_cash_bank_and_wallet(shop):  # noqa: F811
    client, db, tenant = shop
    await _made(client, "/accounts/transfer", {"from_account_code": "3000", "to_account_code": "1000", "amount": "40"})
    body = {"cash": "100", "bank": "2000.50", "wallet": "0"}
    for _ in range(2):
        await _open(client, **body)
    assert await _journals(db, tenant, "opening") == [{"1000": D("60"), "1001": D("2000.50"), "3000": D("-2060.50")}]

    await _open(client, cash="90")
    assert (await _journals(db, tenant, "opening"))[1:] == [{"1000": D("-10"), "3000": D("10")}]
    assert [await _balance(db, tenant, code) for code in ("1000", "1001", "1002")] == [90, D("2000.50"), 0]
    await _check_books(db, tenant)

    accounts = {a["code"]: a["opening_as_of"] for a in (await client.get(f"{T}/accounts")).json()["items"]}
    assert {code for code, day in accounts.items() if day} == {"1000", "1001", "1002"}, "0 was entered too"


async def test_an_opening_for_an_earlier_day_leaves_later_money_alone(shop):  # noqa: F811
    client, db, tenant = shop
    yesterday = shop_today() - timedelta(days=1)
    await _made(client, "/accounts/transfer", {"from_account_code": "3000", "to_account_code": "1000", "amount": "40"})
    for _ in range(2):
        await _open(client, cash="100", as_of=yesterday.isoformat())
    assert await _balance(db, tenant, "1000") == 140
    assert await db.fetchval(
        "SELECT DISTINCT entry_date FROM tenant_data.ledger_entries"
        " WHERE tenant_id = $1 AND reference_type = 'opening'", tenant) == yesterday

    await _open(client, 409, cash="100", as_of=(yesterday - timedelta(days=1)).isoformat())
    await _open(client, cash="150")
    assert await _balance(db, tenant, "1000") == 150


async def test_two_openings_at_once_count_once(shop):  # noqa: F811
    client, db, tenant = shop
    await asyncio.gather(*(_open(client, cash="100") for _ in range(4)))
    assert await _journals(db, tenant, "opening") == [{"1000": D("100"), "3000": D("-100")}]


async def test_only_the_owner_enters_opening_money(shop):  # noqa: F811
    client, db, tenant = shop
    for role in ("manager", "accountant", "cashier"):
        await db.execute(
            "INSERT INTO tenant_data.staff (tenant_id, username, password_hash, full_name, role)"
            " VALUES ($1, $2, $3, $2, $4)",
            tenant, role, pwd_context.hash("password-e2e"), role)
        login = await client.post(f"{T}/auth/login", json={"username": role, "password": "password-e2e"})
        got = await client.post(f"{T}/accounts/opening", json={"cash": "1"}, headers={
            "Authorization": f"Bearer {login.json()['access_token']}"})
        assert got.status_code == 403, got.text
    assert await _count(db, tenant) == 0
