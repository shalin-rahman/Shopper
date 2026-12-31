"""A shop's bank accounts: money goes where the payment names, else to the default. Scratch database."""

from __future__ import annotations

import os
from uuid import uuid4

import pytest

from scripts.check_books import check_shop
from tests.integration.test_invoice_money import _customer, _invoice, _pay
from tests.integration.test_ledger_sales import D, T, _balance, _check_books
from tests.integration.test_pos_e2e import live_settings  # noqa: F401
from tests.integration.test_sale_integrity import _product, shop  # noqa: F401

pytestmark = pytest.mark.skipif(
    not (
        os.getenv("INTEGRATION_TEST") == "1"
        and os.getenv("MIGRATE_DATABASE_URL")
        and os.getenv("DATABASE_URL")
    ),
    reason="Set INTEGRATION_TEST=1, MIGRATE_DATABASE_URL and DATABASE_URL to run the bank account checks",
)

BANKS = f"{T}/accounts/banks"


async def _bank(client, name, **more) -> dict:
    made = await client.post(BANKS, json={"name": name, **more})
    assert made.status_code == 201, made.text
    return made.json()


async def _move(client, source, target, amount):
    return await client.post(f"{T}/accounts/transfer", json={
        "from_account_code": source, "to_account_code": target, "amount": amount, "request_id": str(uuid4())})


async def test_money_goes_to_the_named_bank_and_else_to_the_default(shop):  # noqa: F811
    client, db, tenant = shop
    customer = await _customer(client, "C1")
    invoice = await _invoice(client, await _product(client), qty="5", customer=customer)

    # Before any bank account is set up, bank money is 1001 and a card's is 1003, as it was.
    assert (await _pay(client, invoice["id"], "10", payment_method="bank")).status_code == 201
    assert (await _pay(client, invoice["id"], "10", payment_method="card")).status_code == 201
    assert (await _balance(db, tenant, "1001"), await _balance(db, tenant, "1003")) == (10, 10)

    first = await _bank(client, "City", account_no="123")
    second = await _bank(client, "Brac")
    assert (first["account_code"], first["is_default"]) == ("1001", True)
    assert (second["account_code"], second["is_default"]) == ("1011", False)
    assert (await client.post(BANKS, json={"name": "city"})).status_code == 409

    paid = await _pay(client, invoice["id"], "100", payment_method="bank", bank_account_id=second["id"])
    assert paid.status_code == 201, paid.text
    # An old till's payload names no account.
    assert (await _pay(client, invoice["id"], "20", payment_method="card")).status_code == 201
    assert (await _balance(db, tenant, "1001"), await _balance(db, tenant, "1011")) == (30, 100)

    assert (await _pay(client, invoice["id"], "1", bank_account_id=second["id"])).status_code == 422
    wrong = await _pay(client, invoice["id"], "1", payment_method="bank", bank_account_id=str(uuid4()))
    assert wrong.status_code == 422

    assert (await _move(client, "1011", "1001", "40")).status_code == 201
    assert (await _balance(db, tenant, "1001"), await _balance(db, tenant, "1011")) == (70, 60)

    # The default cannot be switched off; another can, takes no more money, and can be emptied.
    off = await client.put(f"{BANKS}/{first['id']}", json={"name": "City", "is_active": False})
    assert off.status_code == 409
    off = await client.put(f"{BANKS}/{second['id']}", json={"name": "Brac Bank", "is_active": False})
    assert off.status_code == 200, off.text
    refused = await _pay(client, invoice["id"], "1", payment_method="bank", bank_account_id=second["id"])
    assert (refused.status_code, refused.json()["detail"]) == (422, "This bank account is closed")
    assert (await _move(client, "1001", "1011", "1")).status_code == 409
    assert (await _move(client, "1011", "1001", "60")).status_code == 201
    assert await _balance(db, tenant, "1011") == D("0")

    sheet = (await client.get(f"{T}/books/trial-balance?date_from=2000-01-01&date_to=2999-01-01")).json()
    assert "Brac Bank" in str(sheet)
    await _check_books(db, tenant)
    assert await check_shop(db, tenant) == []
