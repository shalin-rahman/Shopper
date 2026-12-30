"""Money and staff endpoints reject bad bodies with 422 and enforce roles (decision D2)."""

from decimal import Decimal
from uuid import UUID

import asyncpg
import pytest
from fastapi import HTTPException

from conftest import _make_token
from core.dependencies import BranchChoice
from routers.accounts import transfer_funds
from routers.expenses import create_expense
from routers.staff import create_staff
from schemas import AccountTransferCreate, ExpenseCreate, StaffCreate
from tests.unit.ledger_fake import LedgerFake

MAIN = BranchChoice(None)
ADMIN = {"uid": str(UUID(int=0)), "role": "admin", "tid": "t"}
TRANSFER = {"from_account_code": "1000", "to_account_code": "1001", "amount": "100.50"}
SUPPLIER_PAYMENT = {
    "supplier_id": str(UUID(int=1)),
    "payment_no": "SP-1",
    "amount": "10",
    "payment_method": "cash",
}


def _headers(role):
    return {"X-Shopper-Tenant": "demo", "Authorization": f"Bearer {_make_token(role)}"}


class Conn:
    def __init__(self, error=None):
        self.error = error
        self.calls = []
        self.ledger = LedgerFake()

    async def fetchrow(self, sql, *args):
        if self.error:
            raise self.error
        self.calls.append(("fetchrow", sql, args))
        if "FROM tenant_data.accounts" in sql:
            return {"id": UUID(int=len(self.calls))}
        return {"id": UUID(int=5), "amount": args[2], "created_at": None}

    async def fetchval(self, sql, *args):
        self.calls.append(("fetchval", sql, args))
        # No bank account is switched off or set up.
        return None if "bank_accounts" in sql else UUID(int=8)

    async def fetch(self, sql, *args):
        return await self.ledger.fetch(sql, *args)

    async def execute(self, sql, *args):
        await self.ledger.execute(sql, *args)


class Tx:
    def __init__(self, conn):
        self.conn = conn

    async def __aenter__(self):
        return self.conn

    async def __aexit__(self, *exc):
        return False


class Ctx:
    tenant_id = UUID(int=9)
    subdomain = "acme"

    def __init__(self, conn):
        self.conn = conn

    def transaction(self):
        return Tx(self.conn)


@pytest.mark.parametrize(
    "body",
    [
        {**TRANSFER, "amount": "abc"},
        {**TRANSFER, "amount": "0"},
        {**TRANSFER, "amount": "1.005"},
        {**TRANSFER, "to_account_code": "CASH"},
        {"to_account_code": "BANK", "amount": "5"},
    ],
)
def test_bad_transfer_is_422(client, body):
    r = client.post("/v1/tenant/accounts/transfer", json=body, headers=_headers("accountant"))
    assert r.status_code == 422


@pytest.mark.parametrize("body", [
    {}, {"cash": "-1"}, {"bank": "1.005"}, {"wallet": "x"}, {"as_of": "2026-01-01"}, {"cash": "1", "as_of": "2999-01-01"},
])
def test_bad_opening_balance_is_422(client, body):
    r = client.post("/v1/tenant/accounts/opening", json=body, headers=_headers("admin"))
    assert r.status_code == 422


def test_cashier_cannot_transfer(client):
    r = client.post("/v1/tenant/accounts/transfer", json=TRANSFER, headers=_headers("cashier"))
    assert r.status_code == 403


@pytest.mark.parametrize("role", ["accountant", "manager", "admin"])
def test_money_roles_pass_the_role_check(client, role):
    # A bad body reaching validation shows the role check let the caller through.
    r = client.post("/v1/tenant/accounts/transfer", json={}, headers=_headers(role))
    assert r.status_code == 422


@pytest.mark.asyncio
async def test_transfer_writes_both_ledger_sides():
    conn = Conn()
    out = await transfer_funds(Ctx(conn), AccountTransferCreate(**TRANSFER), ADMIN, MAIN)
    assert out == {"status": "success", "transfer_id": str(UUID(int=8))}
    assert conn.ledger.lines() == [("1001", Decimal("100.50"), 0, UUID(int=8)), ("1000", 0, Decimal("100.50"), UUID(int=8))]


def test_supplier_payment_cashier_is_403(client):
    r = client.post("/v1/tenant/procurement/payments", json=SUPPLIER_PAYMENT, headers=_headers("cashier"))
    assert r.status_code == 403


def test_supplier_payment_accountant_passes_role_check(client):
    r = client.post("/v1/tenant/procurement/payments", json={}, headers=_headers("accountant"))
    assert r.status_code == 422


@pytest.mark.parametrize(
    "body",
    [
        {"category_id": "not-a-uuid", "amount": "10"},
        {"category_id": str(UUID(int=1)), "amount": "-1"},
        {"category_id": str(UUID(int=1))},
    ],
)
def test_bad_expense_is_422(client, body):
    r = client.post("/v1/tenant/expenses", json=body, headers=_headers("cashier"))
    assert r.status_code == 422


@pytest.mark.asyncio
async def test_expense_with_unknown_category_is_404():
    conn = Conn(error=asyncpg.ForeignKeyViolationError("fk"))
    body = ExpenseCreate(category_id=UUID(int=1), amount="10")
    with pytest.raises(HTTPException) as exc:
        await create_expense(Ctx(conn), body, ADMIN, MAIN)
    assert exc.value.status_code == 404


@pytest.mark.asyncio
async def test_expense_without_description_uses_default_ledger_text():
    conn = Conn()
    await create_expense(Ctx(conn), ExpenseCreate(category_id=UUID(int=1), amount="10"), ADMIN, MAIN)
    assert conn.ledger.journals[0]["descriptions"] == ["Business Expense"] * 2


@pytest.mark.parametrize(
    "body",
    [
        {"username": "rina", "role": "cashier"},
        {"username": "rina", "password": "pw-123456", "role": "owner"},
        {"username": "rina", "password": "short"},
        {"username": "ri na", "password": "pw-123456"},
        {"username": "rina", "password": "pw-123456", "branch_id": "not-a-uuid"},
    ],
)
def test_bad_staff_body_is_422(client, body):
    r = client.post("/v1/tenant/staff", json=body, headers=_headers("admin"))
    assert r.status_code == 422


@pytest.mark.parametrize("password", ["short", "x" * 129])
def test_bad_new_password_is_422(client, password):
    r = client.patch(f"/v1/tenant/staff/{UUID(int=1)}", json={"password": password}, headers=_headers("admin"))
    assert r.status_code == 422


def test_manager_cannot_reset_a_password(client):
    r = client.patch(f"/v1/tenant/staff/{UUID(int=1)}", json={"password": "pw-123456"}, headers=_headers("manager"))
    assert r.status_code == 403


def test_manager_cannot_create_staff(client):
    body = {"username": "rina", "password": "pw-123456"}
    r = client.post("/v1/tenant/staff", json=body, headers=_headers("manager"))
    assert r.status_code == 403


@pytest.mark.asyncio
async def test_duplicate_username_is_409():
    conn = Conn(error=asyncpg.UniqueViolationError("dup"))
    with pytest.raises(HTTPException) as exc:
        await create_staff(Ctx(conn), StaffCreate(username="rina", password="pw-123456"), ADMIN)
    assert exc.value.status_code == 409


@pytest.mark.asyncio
async def test_staff_role_defaults_to_cashier():
    conn = Conn()
    await create_staff(Ctx(conn), StaffCreate(username="rina", password="pw-123456"), ADMIN)
    args = conn.calls[0][2]
    assert args[4] == "cashier"
    assert args[2] != "pw-123456"
