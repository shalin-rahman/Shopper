from __future__ import annotations
from fastapi import APIRouter, HTTPException
from core.clock import shop_today
from core.tenant_context import TenantCtxDep
from core.dependencies import AccountantDep, AdminDep, BranchDep
from schemas import AccountOpeningSet, AccountTransferCreate
from services.ledger import EQUITY, money_account, post, post_pair, signed_line
from services.payment_settlement import once_per_request, request_id_used
from services.stock import main_branch_id

router = APIRouter(prefix="/v1/tenant/accounts", tags=["accounting"])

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


async def _save_transfer(ctx, body: AccountTransferCreate, auth, branch) -> dict:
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
            branch_id=await branch.resolve(conn), created_by=auth["uid"],
        )

    return {"status": "success", "transfer_id": str(tx_id)}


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
