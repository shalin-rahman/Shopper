from __future__ import annotations
from uuid import UUID

import asyncpg
from fastapi import APIRouter, HTTPException
from core.modules import require_module
from core.clock import shop_today
from core.tenant_context import TenantCtxDep
from core.dependencies import AccountantDep, AdminDep, BranchDep, ManagerDep, StaffDep
from schemas import AccountOpeningSet, AccountTransferCreate, AccountTransferEdit, BankAccountCreate, BankAccountUpdate
from services import voids
from services.ledger import EQUITY, money_account, post, post_pair, signed_line
from services.payment_settlement import once_per_request, request_id_used
from services.stock import main_branch_id

router = APIRouter(prefix="/v1/tenant/accounts", tags=["accounting"], dependencies=[require_module("accounting")])

@router.get("")
async def list_accounts(ctx: TenantCtxDep, _auth: AccountantDep):
    from core.config import get_settings
    settings = get_settings()

    if ctx.dedicated_db is None and settings.testing:
        from utils.seed_loader import accounts as seed_accounts
        return {"items": seed_accounts(ctx.subdomain or "demo")}

    async with ctx.transaction() as conn:
        rows = await conn.fetch("SELECT * FROM tenant_data.accounts ORDER BY code")
    return {"items": [dict(r) for r in rows]}

@router.post("/transfer", status_code=201)
async def transfer_funds(ctx: TenantCtxDep, body: AccountTransferCreate, auth: AccountantDep, branch: BranchDep):
    """
    Moves money between cash, bank, wallet and card accounts, or to and from the owner.
    """
    return await once_per_request(body.request_id, lambda: _save_transfer(ctx, body, auth, branch))


async def _save_transfer(ctx, body: AccountTransferCreate, auth, branch, entry_date=None, branch_id=None) -> dict:
    from_code = body.from_account_code
    to_code = body.to_account_code
    amount = body.amount

    async with ctx.transaction() as conn:
        if body.request_id:
            earlier = await conn.fetchrow(
                """
                SELECT t.id, t.amount, f.code AS from_code, d.code AS to_code
                FROM tenant_data.account_transfers t
                JOIN tenant_data.accounts f ON f.id = t.from_account_id
                JOIN tenant_data.accounts d ON d.id = t.to_account_id
                WHERE t.request_id = $1
                """,
                body.request_id,
            )
            if earlier:
                if (earlier["from_code"], earlier["to_code"], earlier["amount"]) != (from_code, to_code, amount):
                    raise request_id_used()
                return {"status": "success", "transfer_id": str(earlier["id"])}

        # Verify accounts exist
        from_acc = await conn.fetchrow("SELECT id FROM tenant_data.accounts WHERE code = $1", from_code)
        to_acc = await conn.fetchrow("SELECT id FROM tenant_data.accounts WHERE code = $1", to_code)
        
        if not from_acc or not to_acc:
            raise HTTPException(status_code=404, detail="Account(s) not found")
        # Money may leave a bank account that is switched off, but none goes into it.
        if await conn.fetchval(
            "SELECT 1 FROM tenant_data.bank_accounts WHERE account_code = $1 AND NOT is_active", to_code
        ):
            raise HTTPException(status_code=409, detail="This bank account is switched off")

        tx_id = await conn.fetchval(
            """
            INSERT INTO tenant_data.account_transfers (tenant_id, from_account_id, to_account_id, amount, description, staff_id, request_id)
            VALUES ($1, $2, $3, $4, $5, $6, $7)
            RETURNING id
            """,
            ctx.tenant_id, from_acc["id"], to_acc["id"], amount, body.description, auth["uid"],
            body.request_id
        )

        await post_pair(
            conn, ctx, ref_type="transfer", ref_id=tx_id, debit=to_code, credit=from_code, amount=amount,
            text=body.description or f"Transfer from {from_code} to {to_code}",
            branch_id=branch_id or await branch.resolve(conn), created_by=auth["uid"], entry_date=entry_date,
        )

    return {"status": "success", "transfer_id": str(tx_id)}


_TRANSFERS = """
    SELECT t.id, f.code AS from_account_code, d.code AS to_account_code, t.amount, t.description,
           t.created_at, t.voided_at, t.void_reason, v.full_name AS voided_by_name, t.replaces_id
    FROM tenant_data.account_transfers t
    JOIN tenant_data.accounts f ON f.id = t.from_account_id
    JOIN tenant_data.accounts d ON d.id = t.to_account_id
    LEFT JOIN tenant_data.staff v ON v.id = t.voided_by
"""


@router.get("/transfers")
async def list_transfers(ctx: TenantCtxDep, _auth: AccountantDep):
    async with ctx.transaction() as conn:
        rows = await conn.fetch(
            f"{_TRANSFERS} WHERE {voids.current_only('account_transfers', 't')} ORDER BY t.created_at DESC LIMIT 100")
        rows = await voids.with_earlier(conn, rows, _TRANSFERS, "t")
    return {"items": rows}


@router.patch("/transfers/{transfer_id}", status_code=201)
async def edit_transfer(
    ctx: TenantCtxDep, transfer_id: UUID, body: AccountTransferEdit, auth: AdminDep, branch: BranchDep
):
    """Correct a transfer: the old one is cancelled and a new one recorded on the same date."""

    async def save(joined, conn, old):
        if await conn.fetchval("SELECT 1 FROM tenant_data.account_transfers WHERE request_id = $1", body.request_id):
            raise request_id_used()
        row = await conn.fetchrow(_TRANSFERS + " WHERE t.id = $1", old["id"])
        values = voids.given(body, row, "from_account_code", "to_account_code", "amount", "description")
        if values["from_account_code"] == values["to_account_code"]:
            raise HTTPException(status_code=422, detail="from and to accounts must differ")
        values["description"] = values["description"] or None
        _, money_branch = await voids.old_money(conn, "transfer", old["id"], "debit")
        made = await _save_transfer(
            joined, AccountTransferCreate(**values, request_id=body.request_id), auth, branch,
            entry_date=await voids.old_date(conn, "transfer", old["id"]), branch_id=money_branch,
        )
        new_id = UUID(made["transfer_id"])
        await conn.execute(
            "UPDATE tenant_data.account_transfers SET created_at = $2 WHERE id = $1", new_id, old["created_at"]
        )
        return new_id

    try:
        async with ctx.transaction() as conn:
            new = await voids.edit(
                voids.Joined(ctx, conn), "account_transfers", transfer_id, auth, body,
                ref_type="transfer", save=save,
            )
            row = await conn.fetchrow(_TRANSFERS + " WHERE t.id = $1", new["id"])
    except asyncpg.UniqueViolationError:
        raise request_id_used()
    return dict(row)


_BANKS = (
    "SELECT id, name, bank_name, account_no, account_code, is_default, is_active"
    " FROM tenant_data.bank_accounts"
)


@router.get("/banks")
async def list_bank_accounts(ctx: TenantCtxDep, _auth: StaffDep):
    """The shop's bank accounts, for the payment forms."""
    async with ctx.transaction() as conn:
        rows = await conn.fetch(_BANKS + " ORDER BY account_code")
    return {"items": [dict(r) for r in rows]}


async def _lock_banks(conn, ctx) -> None:
    """The audit trigger's lock, so two requests cannot take one code or two defaults."""
    await conn.execute("SELECT pg_advisory_xact_lock(hashtextextended($1::text, 0))", str(ctx.tenant_id))


@router.post("/banks", status_code=201)
async def add_bank_account(ctx: TenantCtxDep, body: BankAccountCreate, _auth: ManagerDep):
    """The first uses account 1001 and is the default; each later one gets its own from 1011 on."""
    async with ctx.transaction() as conn:
        await _lock_banks(conn, ctx)
        banks = await conn.fetch(_BANKS)
        if any(b["name"].casefold() == body.name.casefold() for b in banks):
            raise HTTPException(status_code=409, detail="There is already a bank account with this name")
        code = "1001"
        if banks:
            last = await conn.fetchval(
                "SELECT max(code) FROM tenant_data.accounts WHERE code ~ '^10[1-9][0-9]$'"
            )
            number = int(last) + 1 if last else 1011
            if number > 1099:
                raise HTTPException(status_code=409, detail="No more bank accounts can be added")
            code = str(number)
        await conn.execute(
            """
            INSERT INTO tenant_data.accounts (tenant_id, code, name_en, name_bn, account_type, is_system)
            VALUES ($1, $2, $3, $3, 'asset', true)
            ON CONFLICT (tenant_id, code) DO UPDATE SET name_en = $3, name_bn = $3
            """,
            ctx.tenant_id, code, body.name,
        )
        row = await conn.fetchrow(
            """
            INSERT INTO tenant_data.bank_accounts (tenant_id, name, bank_name, account_no, account_code, is_default)
            VALUES ($1, $2, $3, $4, $5, $6)
            RETURNING id, name, bank_name, account_no, account_code, is_default, is_active
            """,
            ctx.tenant_id, body.name, body.bank_name, body.account_no, code, not banks,
        )
    return dict(row)


@router.put("/banks/{bank_id}")
async def update_bank_account(ctx: TenantCtxDep, bank_id: UUID, body: BankAccountUpdate, _auth: ManagerDep):
    """Renames, switches off or on, or makes it the default. An account is never deleted."""
    async with ctx.transaction() as conn:
        await _lock_banks(conn, ctx)
        banks = await conn.fetch(_BANKS)
        bank = next((b for b in banks if b["id"] == bank_id), None)
        if not bank:
            raise HTTPException(status_code=404, detail="Bank account not found")
        if any(b["id"] != bank_id and b["name"].casefold() == body.name.casefold() for b in banks):
            raise HTTPException(status_code=409, detail="There is already a bank account with this name")
        is_default = body.is_default or bank["is_default"]
        if is_default and not body.is_active:
            raise HTTPException(status_code=409, detail="Make another bank account the default first")
        if is_default and not bank["is_default"]:
            await conn.execute("UPDATE tenant_data.bank_accounts SET is_default = false WHERE is_default")
        row = await conn.fetchrow(
            """
            UPDATE tenant_data.bank_accounts
            SET name = $2, bank_name = $3, account_no = $4, is_default = $5, is_active = $6
            WHERE id = $1
            RETURNING id, name, bank_name, account_no, account_code, is_default, is_active
            """,
            bank_id, body.name, body.bank_name, body.account_no, is_default, body.is_active,
        )
        await conn.execute(
            "UPDATE tenant_data.accounts SET name_en = $2, name_bn = $2 WHERE code = $1",
            bank["account_code"], body.name,
        )
    return dict(row)


@router.post("/opening")
async def set_opening_money(ctx: TenantCtxDep, body: AccountOpeningSet, auth: AdminDep):
    """
    Sets what the shop has in cash, bank and mobile wallet at the end of a day. Only the difference
    from the books is posted, against the owner's capital, so sending it again changes nothing.
    """
    as_of = body.as_of or shop_today()
    wanted = {
        money_account(method): amount
        for method, amount in (("cash", body.cash), ("bank", body.bank), ("wallet", body.wallet))
        if amount is not None
    }
    async with ctx.transaction() as conn:
        # The audit trigger's lock, taken before reading: no journal can be half written, and a
        # second request waits. Nothing else is locked yet, so this cannot deadlock with a sale.
        await conn.execute("SELECT pg_advisory_xact_lock(hashtextextended($1::text, 0))", str(ctx.tenant_id))
        entered = await conn.fetchval(
            "SELECT max(opening_as_of) FROM tenant_data.accounts WHERE code = ANY($1::text[])", list(wanted)
        )
        if entered and as_of < entered:
            raise HTTPException(
                status_code=409,
                detail=f"Opening balances were entered for {entered:%d-%m-%Y}. Use that day or a later one",
            )
        rows = await conn.fetch(
            """
            SELECT account_code, SUM(debit - credit) AS net FROM tenant_data.ledger_entries
            WHERE account_code = ANY($1::text[]) AND entry_date <= $2 GROUP BY account_code
            """,
            list(wanted), as_of,
        )
        booked = {row["account_code"]: row["net"] for row in rows}
        changes = {code: amount - booked.get(code, 0) for code, amount in wanted.items()}
        changes[EQUITY] = -sum(changes.values())
        branch_id = await main_branch_id(conn)
        await post(
            conn, ctx, ref_type="opening", ref_id=ctx.tenant_id, entry_date=as_of, created_by=auth["uid"],
            lines=[signed_line(code, change, "Opening balance", branch_id) for code, change in changes.items()],
        )
        await conn.execute(
            "UPDATE tenant_data.accounts SET opening_as_of = $1 WHERE code = ANY($2::text[])", as_of, list(wanted)
        )
    return {"status": "success", "as_of": as_of.isoformat()}
