"""Unit tests for backend fixes: health check, customer/supplier/staff updates, receipts, procurement, export list."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from uuid import UUID

import pytest
from fastapi import HTTPException

from conftest import _make_token
from core.dependencies import BranchChoice
from routers.customers import create_collection, create_customer, update_customer
from routers.expenses import create_expense
from routers.procurement import record_supplier_payment
from routers.receipts import get_pdf_receipt
from routers.staff import update_staff
from routers.suppliers import create_supplier, update_supplier
from schemas import (
    CustomerCollectionCreate,
    CustomerCreate,
    CustomerUpdate,
    ExpenseCreate,
    StaffUpdate,
    SupplierCreate,
    SupplierPaymentCreate,
    SupplierUpdate,
)
from services.migration_service import TENANT_EXPORT_TABLES
from tests.unit.ledger_fake import LedgerFake

ADMIN = {"uid": str(UUID(int=1)), "role": "admin", "tid": str(UUID(int=9))}
CASHIER = {"uid": str(UUID(int=2)), "role": "cashier", "tid": str(UUID(int=9))}


def _headers(role: str = "admin"):
    return {"X-Shopper-Tenant": "demo", "Authorization": f"Bearer {_make_token(role)}"}


class FakeConn:
    def __init__(self, *, rows=None, po_row=None, exists=True):
        self.calls = []
        self.rows = rows or {}
        self.po_row = po_row
        self.exists = exists

    async def fetchval(self, sql, *args):
        self.calls.append(("fetchval", sql, args))
        return UUID(int=10) if self.exists else None

    async def fetchrow(self, sql, *args):
        self.calls.append(("fetchrow", sql, args))
        if "AS total_due" in sql:
            return self.rows.get("default")  # a customer or supplier with its dues
        if "FROM tenant_data.purchase_orders" in sql:
            return self.po_row
        if "FROM tenant_data.invoices" in sql:
            return self.rows.get("invoice")
        if "FROM platform.tenant_settings" in sql:
            return self.rows.get("settings")
        if "FROM tenant_data.staff" in sql and "FOR UPDATE" in sql:
            return {"id": args[0], "branch_id": None} if self.exists else None
        if "FROM tenant_data.customers" in sql and "FOR UPDATE" in sql:
            return {"id": args[0]} if self.exists else None
        if "FROM tenant_data.suppliers" in sql and "FOR UPDATE" in sql:
            return {"id": args[0]} if self.exists else None
        return self.rows.get("default")

    async def fetch(self, sql, *args):
        self.calls.append(("fetch", sql, args))
        if "FROM tenant_data.invoice_lines" in sql:
            return self.rows.get("lines", [])
        return []

    async def execute(self, sql, *args):
        self.calls.append(("execute", sql, args))


class FakeTx:
    def __init__(self, conn):
        self.conn = conn

    async def __aenter__(self):
        return self.conn

    async def __aexit__(self, *exc):
        return False


class FakeCtx:
    tenant_id = UUID(int=9)
    subdomain = "demo"

    def __init__(self, conn):
        self.conn = conn

    def transaction(self):
        return FakeTx(self.conn)


def test_health_returns_service_breakdown(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["services"]["api"] == "up"
    assert "database" in body["services"]
    assert "redis" in body["services"]


@pytest.mark.asyncio
async def test_create_customer_defaults_blank_name_bn_to_name_en():
    now = datetime.utcnow()
    default_row = {
        "id": UUID(int=5),
        "tenant_id": UUID(int=9),
        "code": "C-1",
        "name_en": "Dhaka Mart",
        "name_bn": "Dhaka Mart",
        "phone": "01700000000",
        "email": None,
        "billing_address_en": None,
        "billing_address_bn": None,
        "created_at": now,
    }
    conn = FakeConn(rows={"default": default_row})
    out = await create_customer(
        FakeCtx(conn),
        CustomerCreate(code="C-1", name_en="Dhaka Mart", phone="01700000000"),
        ADMIN,
    )
    assert out.name_bn == "Dhaka Mart"
    insert_args = conn.calls[0][2]
    assert insert_args[3] == "Dhaka Mart"


@pytest.mark.asyncio
async def test_update_customer_404_when_missing():
    conn = FakeConn(exists=False)
    with pytest.raises(HTTPException) as exc:
        await update_customer(FakeCtx(conn), UUID(int=5), CustomerUpdate(phone="018"), ADMIN)
    assert exc.value.status_code == 404


@pytest.mark.asyncio
async def test_collection_debits_the_account_of_its_method():
    ledger = LedgerFake()

    class CollectionConn(FakeConn):
        async def fetch(self, sql, *args):
            return await ledger.fetch(sql, *args)

        async def execute(self, sql, *args):
            return await ledger.execute(sql, *args)

        async def fetchrow(self, sql, *args):
            if "request_id = $1" in sql or "WHERE source = $1" in sql:
                return None  # not recorded before
            return await super().fetchrow(sql, *args)

        async def fetchval(self, sql, *args):
            if "FROM tenant_data.invoice_settlements" in sql:
                return Decimal("0")  # nothing paid yet
            return await super().fetchval(sql, *args)

    now = datetime.utcnow()
    row = {
        "id": UUID(int=7),
        "customer_id": UUID(int=5),
        "amount": Decimal("500.00"),
        "unapplied_amount": Decimal("0.00"),
        "payment_method": "bkash",
        "reference_no": "BK-1",
        "notes": None,
        "created_at": now,
    }
    invoice = {
        "id": UUID(int=8), "customer_id": UUID(int=5), "branch_id": None,
        "status": "issued", "total_amount": Decimal("500.00"),
    }
    conn = CollectionConn(rows={"default": row, "invoice": invoice})
    out = await create_collection(
        FakeCtx(conn),
        CustomerCollectionCreate(
            customer_id=UUID(int=5),
            invoice_id=UUID(int=8),
            amount=Decimal("500.00"),
            payment_method="bkash",
            reference_no="BK-1",
            request_id=UUID(int=11),
        ),
        ADMIN,
        BranchChoice(None),
    )
    assert out.amount == Decimal("500.00")
    branch = UUID(int=10)  # the invoice has none, so both lines take the main branch
    assert ledger.lines() == [("1002", 500, 0, branch), ("1100", 0, 500, branch)]


@pytest.mark.asyncio
async def test_create_supplier_defaults_name_bn_and_update_works():
    now = datetime.utcnow()
    row = {
        "id": UUID(int=6),
        "tenant_id": UUID(int=9),
        "code": "S-1",
        "name_en": "Bengal Traders",
        "name_bn": "Bengal Traders",
        "contact_person": None,
        "phone": "019",
        "email": None,
        "address": None,
        "created_at": now,
        "updated_at": now,
    }
    conn = FakeConn(rows={"default": row})
    created = await create_supplier(
        FakeCtx(conn),
        SupplierCreate(code="S-1", name_en="Bengal Traders", phone="019"),
        ADMIN,
    )
    assert created["name_bn"] == "Bengal Traders"
    updated = await update_supplier(FakeCtx(conn), UUID(int=6), SupplierUpdate(phone="018"), ADMIN)
    assert updated["id"] == UUID(int=6)


@pytest.mark.asyncio
async def test_supplier_payment_blocks_overpayment():
    sup_id = UUID(int=11)
    po_id = UUID(int=12)
    conn = FakeConn(po_row={"id": po_id, "supplier_id": sup_id, "status": "received", "balance_due": Decimal("100.00")})
    with pytest.raises(HTTPException) as exc:
        await record_supplier_payment(
            FakeCtx(conn),
            SupplierPaymentCreate(
                supplier_id=sup_id,
                po_id=po_id,
                payment_no="SP-OVER",
                amount=Decimal("150.00"),
                payment_method="cash",
            ),
            ADMIN,
            BranchChoice(None),
        )
    assert exc.value.status_code == 409


@pytest.mark.asyncio
async def test_update_staff_requires_admin():
    conn = FakeConn()
    with pytest.raises(HTTPException) as exc:
        await update_staff(FakeCtx(conn), UUID(int=3), StaffUpdate(role="manager"), CASHIER)
    assert exc.value.status_code == 403


@pytest.mark.asyncio
async def test_expense_posts_double_entry_5001_and_1000():
    now = datetime.utcnow()
    ledger = LedgerFake()

    class ExpenseConn(FakeConn):
        fetch, execute = ledger.fetch, ledger.execute

    await create_expense(
        FakeCtx(ExpenseConn(rows={"default": {"id": UUID(int=4), "amount": Decimal("25.00"), "created_at": now}})),
        ExpenseCreate(category_id=UUID(int=1), amount=Decimal("25.00")),
        ADMIN,
        BranchChoice(None),
    )
    assert ledger.lines() == [("5001", 25, 0, UUID(int=10)), ("1000", 0, 25, UUID(int=10))]


@pytest.mark.asyncio
async def test_pdf_receipt_reads_vat_amount_and_supports_bn_lang():
    now = datetime.utcnow()
    inv = {
        "id": UUID(int=1),
        "invoice_no": "INV-100",
        "branch_id": None,
        "created_at": now,
        "status": "issued",
        "buyer_name_en": "Walk-in",
        "buyer_name_bn": "নগদ ক্রেতা",
        "phone": "017",
        "subtotal": Decimal("100.00"),
        "discount": Decimal("0"),
        "total_vat": Decimal("15.00"),
        "total_amount": Decimal("115.00"),
        "amount_paid": Decimal("115.00"),
        "balance_due": Decimal("0"),
    }
    lines = [
        {
            "name_en": "Tea",
            "name_bn": "চা",
            "description": "Tea",
            "sku": "TEA-1",
            "qty": Decimal("2"),
            "unit_price": Decimal("50.00"),
            "vat_amount": Decimal("15.00"),
            "line_total": Decimal("115.00"),
        }
    ]
    conn = FakeConn(rows={"invoice": inv, "lines": lines, "settings": {"legal_title_en": "Shop", "legal_title_bn": "দোকান", "bin": "123"}})
    resp = await get_pdf_receipt(FakeCtx(conn), UUID(int=1), ADMIN, BranchChoice(None), lang="bn")
    assert resp.media_type == "application/pdf"
    assert resp.body.startswith(b"%PDF")


def test_export_tables_include_core_financial_and_procurement_tables():
    for required in (
        "branches",
        "staff",
        "suppliers",
        "purchase_orders",
        "po_lines",
        "accounts",
        "expenses",
        "ledger_entries",
        "audit_log",
    ):
        assert required in TENANT_EXPORT_TABLES


def test_a_customers_number_replaces_every_kept_number():
    from services.buyer import over

    kept = {"buyer_name_en": "Old Trading", "buyer_bin": "111", "phone": "01700000000"}
    new = over(kept, {"buyer_name_en": "Karim", "buyer_nid": "222"})
    assert new == {"buyer_name_en": "Karim", "buyer_nid": "222", "phone": "01700000000"}
    # With no number of its own, the customer changes no name beside the kept number.
    assert over(kept, {"buyer_name_en": "Karim"}) == kept
    assert over(None, None) is None
