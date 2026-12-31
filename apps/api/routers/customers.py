from __future__ import annotations

import json
from uuid import UUID
from decimal import Decimal

import asyncpg
from fastapi import APIRouter, HTTPException, Response
from pydantic import Field

from schemas import (
    CollectionApply,
    CustomerCollectionCreate,
    CustomerCollectionOut,
    CustomerCreate,
    CustomerOut,
    CustomerUpdate,
    OpeningDueSet,
    StatementOut,
)
from schemas.customer import CounterMethod, CreditTerms, CustomerType
from core.modules import require_module
from core.clock import shop_today
from core.paging import PageDep, fetch_page
from core.tenant_context import TenantCtxDep
from core.dependencies import MANAGER_ROLES, AccountantDep, AdminDep, BranchDep, ManagerDep, StaffDep
from services import voids
from services.buyer import link_customer
from services.ledger import RECEIVABLE, post_money
from services.party import (
    CUSTOMER, credit_exceeded, lock_customers, dues_query, party_with_dues, set_opening_due,
)
from services.payment_settlement import drawer_branch, lock_invoice, request_id_used, settle_invoice, reverse_settlement
from services.statement_pdf import StatementDep, answer_statement

router = APIRouter(prefix="/v1/tenant/customers", tags=["customers"], dependencies=[require_module("customers")])


@router.get("", response_model=list[CustomerOut])
async def list_customers(
    ctx: TenantCtxDep, _auth: StaffDep, response: Response, page: PageDep,
    customer_type: CustomerType | None = None,
):
    from core.config import get_settings
    settings = get_settings()

    if ctx.dedicated_db is None and settings.testing:
        from utils.seed_loader import customers as seed_customers
        return [
            CustomerOut(
                id=UUID(c["id"]),
                tenant_id=UUID(c["tenant_id"]),
                code=c["code"],
                name_en=c["name_en"],
                name_bn=c["name_bn"],
                phone=c["phone"],
                email=c["email"],
                billing_address_en=c["billing_address_en"],
                billing_address_bn=c["billing_address_bn"],
                tin=c.get("tin"),
                created_at=c["created_at"],
            )
            for c in seed_customers(ctx.subdomain or "demo")
        ]

    async with ctx.transaction() as conn:
        await conn.execute("SET LOCAL jit = off")  # compiling the dues query costs more than running it
        rows = await fetch_page(
            conn, response, page,
            f"SELECT * FROM ({dues_query(CUSTOMER)}) dues WHERE $2::text IS NULL OR customer_type = $2",
            (None, customer_type), search=("code", "name_en", "name_bn", "phone"), order="code, id",
        )
    return [_row_to_out(r) for r in rows]


def _check_may_set_terms(body: CreditTerms, auth: dict) -> None:
    # Checked here, not on the route: every role may write the other fields.
    if body.model_fields_set & CreditTerms.model_fields.keys() and auth.get("role") not in MANAGER_ROLES:
        raise HTTPException(status_code=403, detail="Only a manager can set credit terms")


async def _next_code(conn: asyncpg.Connection, tenant_id: UUID) -> str:
    """One above the highest `C` number. The lock holds other creates until this one is saved."""
    await conn.execute("SELECT pg_advisory_xact_lock(hashtextextended($1, 0))", f"customer_code:{tenant_id}")
    highest = await conn.fetchval(
        "SELECT max(substring(code from 2)::numeric) FROM tenant_data.customers WHERE code ~ '^C[0-9]{1,9}$'")
    number = int(highest or 0) + 1
    # A typed code of ten digits or more is not counted above, and can be the next one.
    while await conn.fetchval("SELECT 1 FROM tenant_data.customers WHERE code = $1", f"C{number}"):
        number += 1
    return f"C{number}"


@router.post("", response_model=CustomerOut, status_code=201)
async def create_customer(ctx: TenantCtxDep, body: CustomerCreate, _auth: StaffDep):
    _check_may_set_terms(body, _auth)
    name_en = body.name_en.strip()
    name_bn = (body.name_bn or "").strip() or name_en
    async with ctx.transaction() as conn:
        code = body.code if body.code else await _next_code(conn, ctx.tenant_id)
        try:
            made = await conn.fetchrow(
                """
                INSERT INTO tenant_data.customers (
                    tenant_id, code, name_en, name_bn, phone, email,
                    billing_address_en, billing_address_bn, bin, nid, tin,
                    credit_allowed, credit_unlimited, credit_limit,
                    customer_type, delivery_address, attributes
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15, $16, $17::jsonb)
                RETURNING id
                """,
                ctx.tenant_id,
                code,
                name_en,
                name_bn,
                body.phone,
                body.email,
                body.billing_address_en,
                body.billing_address_bn,
                body.bin,
                body.nid,
                body.tin,
                body.credit_allowed,
                body.credit_unlimited,
                body.credit_limit,
                body.customer_type,
                body.delivery_address,
                json.dumps(body.attributes),
            )
        except asyncpg.exceptions.UniqueViolationError:
            raise HTTPException(status_code=409, detail="Customer code already exists")
        return _row_to_out(await party_with_dues(conn, CUSTOMER, made["id"]))


@router.patch("/{customer_id}", response_model=CustomerOut)
async def update_customer(ctx: TenantCtxDep, customer_id: UUID, body: CustomerUpdate, _auth: StaffDep):
    _check_may_set_terms(body, _auth)
    async with ctx.transaction() as conn:
        existing = await conn.fetchrow(
            "SELECT id FROM tenant_data.customers WHERE id = $1 FOR NO KEY UPDATE",
            customer_id,
        )
        if not existing:
            raise HTTPException(status_code=404, detail="Customer not found")

        await conn.execute(
            """
            UPDATE tenant_data.customers
            SET name_en = COALESCE($2, name_en),
                name_bn = COALESCE($3, name_bn),
                phone = COALESCE($4, phone),
                email = COALESCE($5, email),
                billing_address_en = COALESCE($6, billing_address_en),
                billing_address_bn = COALESCE($7, billing_address_bn),
                bin = CASE WHEN 'bin' = ANY($11::text[]) THEN $8 ELSE bin END,
                nid = CASE WHEN 'nid' = ANY($11::text[]) THEN $9 ELSE nid END,
                tin = CASE WHEN 'tin' = ANY($11::text[]) THEN $10 ELSE tin END,
                credit_allowed = CASE WHEN 'credit_allowed' = ANY($11::text[]) THEN $12 ELSE credit_allowed END,
                -- An amount and "no limit" replace each other.
                credit_unlimited = CASE WHEN 'credit_unlimited' = ANY($11::text[]) THEN $13
                                        ELSE credit_unlimited AND $14::numeric IS NULL END,
                credit_limit = CASE WHEN 'credit_limit' = ANY($11::text[]) THEN $14
                                    WHEN $13 THEN NULL ELSE credit_limit END,
                customer_type = COALESCE($15, customer_type),
                delivery_address = CASE WHEN 'delivery_address' = ANY($11::text[]) THEN $16
                                        ELSE delivery_address END,
                attributes = CASE WHEN 'attributes' = ANY($11::text[]) THEN $17::jsonb ELSE attributes END,
                updated_at = now()
            WHERE id = $1
            """,
            customer_id,
            body.name_en.strip() if body.name_en is not None else None,
            body.name_bn.strip() if body.name_bn is not None else None,
            body.phone,
            body.email,
            body.billing_address_en,
            body.billing_address_bn,
            body.bin,
            body.nid,
            body.tin,
            list(body.model_fields_set),
            body.credit_allowed,
            body.credit_unlimited,
            body.credit_limit,
            body.customer_type,
            body.delivery_address,
            json.dumps(body.attributes or {}),
        )
        return _row_to_out(await party_with_dues(conn, CUSTOMER, customer_id))


@router.post("/{customer_id}/opening-due", response_model=CustomerOut)
async def set_customer_opening_due(
    ctx: TenantCtxDep, customer_id: UUID, body: OpeningDueSet, auth: ManagerDep, branch: BranchDep
):
    """What this customer owed before the shop used Shopper. Collected like an invoice; send it again to correct it."""
    return _row_to_out(await set_opening_due(ctx, CUSTOMER, customer_id, body, auth, branch))


@router.get("/{customer_id}/statement", response_model=StatementOut)
async def customer_statement(ctx: TenantCtxDep, customer_id: UUID, _auth: StaffDep, choice: StatementDep):
    """Every invoice, return and payment of a range of days, with the balance after each."""
    return await answer_statement(ctx, CUSTOMER, customer_id, choice)


_COLLECTION_SQL = """
    SELECT c.id, c.customer_id, c.amount, c.payment_method, c.reference_no, c.notes, c.created_at, c.collection_date,
           c.voided_at, c.void_reason, c.replaces_id,
           (SELECT full_name FROM tenant_data.staff WHERE id = c.voided_by) AS voided_by_name,
           CASE WHEN c.voided_at IS NOT NULL THEN 0 ELSE c.amount - COALESCE((
               SELECT SUM(s.amount) FROM tenant_data.invoice_settlements s
               WHERE s.collection_id = c.id AND s.status = 'completed'
           ), 0) END AS unapplied_amount
    FROM tenant_data.customer_collections c
"""


async def _read_collection(conn, collection_id: UUID) -> CustomerCollectionOut:
    row = await conn.fetchrow(_COLLECTION_SQL + " WHERE c.id = $1", collection_id)
    return CustomerCollectionOut(**dict(row))


async def _claim_invoice(conn, invoice, customer_id: UUID, paying: Decimal) -> None:
    """The invoice must be this customer's. One without a customer (a till sale) becomes theirs."""
    if invoice["customer_id"] is None:
        # Sold to nobody and linked now, it has not yet been checked against the credit limit.
        await lock_customers(conn, [customer_id])
        unpaid = invoice["balance_due"] - paying
        if unpaid > 0 and await credit_exceeded(conn, customer_id, unpaid):
            await conn.execute(
                "UPDATE tenant_data.invoices SET over_credit_limit = true WHERE id = $1", invoice["id"]
            )
        await link_customer(conn, invoice, customer_id)
    elif invoice["customer_id"] != customer_id:
        raise HTTPException(status_code=400, detail="This invoice belongs to another customer")


@router.post("/collections", response_model=CustomerCollectionOut, status_code=201)
async def create_collection(
    ctx: TenantCtxDep, body: CustomerCollectionCreate, auth: StaffDep, branch: BranchDep
):
    """Record money a customer pays on one of their invoices. The invoice's balance goes down by it."""
    uid = UUID(str(auth["uid"]))
    try:
        async with ctx.transaction() as conn:
            if not await conn.fetchval("SELECT id FROM tenant_data.customers WHERE id = $1", body.customer_id):
                raise HTTPException(status_code=404, detail="Customer not found")
            invoice = await lock_invoice(conn, branch, body.invoice_id)

            earlier = await conn.fetchrow(
                """
                SELECT c.id, c.customer_id, s.invoice_id
                FROM tenant_data.customer_collections c
                LEFT JOIN tenant_data.invoice_settlements s
                  ON s.source = 'collection' AND s.source_reference = c.request_id::text
                WHERE c.request_id = $1
                """,
                body.request_id,
            )
            if earlier:
                if (earlier["customer_id"], earlier["invoice_id"]) != (body.customer_id, body.invoice_id):
                    raise request_id_used()
                return await _read_collection(conn, earlier["id"])

            await _claim_invoice(conn, invoice, body.customer_id, body.amount)
            collection_id = await conn.fetchval(
                """
                INSERT INTO tenant_data.customer_collections (
                    tenant_id, customer_id, amount, payment_method, reference_no, notes, collected_by, request_id
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                RETURNING id
                """,
                ctx.tenant_id, body.customer_id, body.amount, body.payment_method,
                body.reference_no, body.notes, uid, body.request_id,
            )
            # Refuses more than the balance, a draft and a cancelled invoice.
            if not await settle_invoice(
                conn, body.invoice_id, body.amount, body.payment_method, "collection",
                body.request_id, uid, body.reference_no, collection_id,
            ):
                raise request_id_used()

            await post_money(
                conn, ctx, ref_type="collection", ref_id=collection_id, method=body.payment_method,
                amount=body.amount, entry_date=shop_today(), against=RECEIVABLE, branch_id=invoice["branch_id"],
                money_branch_id=await drawer_branch(conn, branch, invoice), created_by=uid,
                bank_account_id=body.bank_account_id,
            )
            return await _read_collection(conn, collection_id)
    except asyncpg.exceptions.UniqueViolationError:
        # Two invoices sent the same request id at the same moment.
        raise request_id_used()


@router.post("/collections/{collection_id}/apply", response_model=CustomerCollectionOut)
async def apply_collection(
    ctx: TenantCtxDep, collection_id: UUID, body: CollectionApply, auth: AccountantDep, branch: BranchDep
):
    """Tie an old collection, made without an invoice, to one. Its cash was already recorded."""
    try:
        async with ctx.transaction() as conn:
            invoice = await lock_invoice(conn, branch, body.invoice_id)
            # The lock makes two applies of one collection take turns.
            collection = await conn.fetchrow(
                """
                SELECT id, customer_id, payment_method, reference_no, voided_at
                FROM tenant_data.customer_collections WHERE id = $1 FOR UPDATE
                """,
                collection_id,
            )
            if not collection:
                raise HTTPException(status_code=404, detail="Collection not found")
            if collection["voided_at"] is not None:
                raise HTTPException(status_code=409, detail="This collection was cancelled")
            rest = (await _read_collection(conn, collection_id)).unapplied_amount
            await _claim_invoice(conn, invoice, collection["customer_id"], body.amount)
            applied = await settle_invoice(
                conn, body.invoice_id, body.amount, collection["payment_method"], "collection",
                body.request_id, UUID(str(auth["uid"])), collection["reference_no"], collection_id,
            )
            # Checked after, so a repeated request returns the first result. This rolls it all back.
            if applied and body.amount > rest:
                raise HTTPException(status_code=400, detail="Amount exceeds what is left of this collection")
            return await _read_collection(conn, collection_id)
    except asyncpg.exceptions.UniqueViolationError:
        raise request_id_used()


@router.get("/collections", response_model=list[CustomerCollectionOut])
async def list_collections(
    ctx: TenantCtxDep, _auth: StaffDep, response: Response, page: PageDep, customer_id: UUID | None = None,
):
    """
    Lists customer collections history.
    """
    query = _COLLECTION_SQL + f" WHERE c.tenant_id = $1 AND {voids.current_only('customer_collections', 'c')}"
    args: list[object] = [ctx.tenant_id]

    if customer_id:
        query += " AND c.customer_id = $2"
        args.append(customer_id)

    async with ctx.transaction() as conn:
        rows = await fetch_page(
            conn, response, page,
            f"SELECT listed_c.*, cu.code AS customer_code, cu.name_en AS customer_en, cu.name_bn AS customer_bn"
            f" FROM ({query}) listed_c LEFT JOIN tenant_data.customers cu ON cu.id = listed_c.customer_id",
            tuple(args), search=("reference_no", "customer_code", "customer_en", "customer_bn"),
            order="collection_date DESC, created_at DESC, id DESC",
        )
        listed = await voids.with_earlier(conn, rows, _COLLECTION_SQL, "c")
    return [CustomerCollectionOut(**r) for r in listed]


class CollectionEdit(voids.VoidRequest):
    amount: Decimal | None = Field(default=None, gt=0, max_digits=18, decimal_places=2)
    payment_method: CounterMethod | None = None
    bank_account_id: UUID | None = None
    reference_no: str | None = None
    notes: str | None = None


async def _lock_applied(conn, branch, collection_id: UUID) -> list:
    """Lock the invoices this collection pays, before the collection itself."""
    rows = await conn.fetch(
        "SELECT DISTINCT invoice_id FROM tenant_data.invoice_settlements"
        " WHERE collection_id = $1 AND status = 'completed' ORDER BY invoice_id",
        collection_id,
    )
    return [await lock_invoice(conn, branch, row["invoice_id"]) for row in rows]


async def _unapply(conn, collection) -> None:
    for settlement in await conn.fetch(
        "SELECT * FROM tenant_data.invoice_settlements"
        " WHERE collection_id = $1 AND status = 'completed' ORDER BY invoice_id",
        collection["id"],
    ):
        await reverse_settlement(conn, settlement)


@router.post("/collections/{collection_id}/void", response_model=CustomerCollectionOut)
async def void_collection(
    ctx: TenantCtxDep, collection_id: UUID, body: voids.VoidRequest, auth: ManagerDep, branch: BranchDep
):
    """Cancel a collection. Its invoices are due again."""
    async with ctx.transaction() as conn:

        async def lock(conn):
            await _lock_applied(conn, branch, collection_id)

        await voids.void(
            voids.Joined(ctx, conn), "customer_collections", collection_id, auth, body,
            ref_type="collection", lock=lock, undo=_unapply,
        )
        return await _read_collection(conn, collection_id)


@router.patch("/collections/{collection_id}", response_model=CustomerCollectionOut, status_code=201)
async def edit_collection(
    ctx: TenantCtxDep, collection_id: UUID, body: CollectionEdit, auth: AdminDep, branch: BranchDep
):
    """Correct a collection: the old one is cancelled and a new one paid against the same invoice."""
    uid = UUID(str(auth["uid"]))
    applied: list = []
    settled: list = []

    async def lock(conn):
        applied.extend(await _lock_applied(conn, branch, collection_id))
        # Read before the undo: a collection applied in part must not settle more than it did.
        settled.append(await conn.fetchval(
            "SELECT sum(amount) FROM tenant_data.invoice_settlements"
            " WHERE collection_id = $1 AND status = 'completed'",
            collection_id,
        ))

    async def save(_joined, conn, old):
        if len(applied) > 1:
            raise HTTPException(
                status_code=409, detail="This collection pays several invoices. Cancel it and take it again."
            )
        invoice = applied[0] if applied else None
        values = voids.given(body, old, "amount", "payment_method", "reference_no", "notes")
        bank, money_branch = await voids.old_money(conn, "collection", old["id"], "debit")
        if body.bank_account_id or values["payment_method"] != old["payment_method"]:
            bank = body.bank_account_id
        new_id = await conn.fetchval(
            """
            INSERT INTO tenant_data.customer_collections (
                tenant_id, customer_id, amount, payment_method, reference_no, notes, collected_by,
                request_id, collection_date, created_at
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10)
            RETURNING id
            """,
            ctx.tenant_id, old["customer_id"], values["amount"], values["payment_method"],
            values["reference_no"] or None, values["notes"] or None, old["collected_by"], body.request_id,
            old["collection_date"], old["created_at"],
        )
        settles = values["amount"]
        if invoice and settled[0] < old["amount"]:
            # Applied in part: an edit must not settle more than before.
            settles = min(settles, settled[0])
        if invoice and not await settle_invoice(
            conn, invoice["id"], settles, values["payment_method"], "collection",
            body.request_id, uid, values["reference_no"] or None, new_id,
        ):
            raise request_id_used()
        branch_id = invoice["branch_id"] if invoice else money_branch
        await post_money(
            conn, ctx, ref_type="collection", ref_id=new_id, method=values["payment_method"],
            amount=values["amount"], entry_date=old["collection_date"], against=RECEIVABLE, branch_id=branch_id,
            money_branch_id=money_branch or await branch.resolve(conn), created_by=uid, bank_account_id=bank,
        )
        return new_id

    try:
        async with ctx.transaction() as conn:
            new = await voids.edit(
                voids.Joined(ctx, conn), "customer_collections", collection_id, auth, body,
                ref_type="collection", save=save, lock=lock, undo=_unapply,
            )
            return await _read_collection(conn, new["id"])
    except asyncpg.exceptions.UniqueViolationError:
        raise request_id_used()


def _row_to_out(row: asyncpg.Record) -> CustomerOut:
    d = dict(row)
    if isinstance(d.get("attributes"), str):
        d["attributes"] = json.loads(d["attributes"])
    return CustomerOut(**d)

# Last, so that no fixed path is taken for an id.
@router.get("/{customer_id}", response_model=CustomerOut)
async def get_customer(ctx: TenantCtxDep, customer_id: UUID, _auth: StaffDep):
    async with ctx.transaction() as conn:
        row = await party_with_dues(conn, CUSTOMER, customer_id)
    return _row_to_out(row)
