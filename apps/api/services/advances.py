"""Money taken on a draft sale, before the goods leave. A registered shop owes its VAT on receipt (D53).

The advance is held against 2300 and has its own Mushak 6.3. Issuing the sale turns it into a payment
and takes it off the 6.3 of the sale, so VAT is charged only on the rest.
"""
from decimal import ROUND_HALF_UP, Decimal
from uuid import UUID, uuid4

from fastapi import HTTPException

from core.clock import shop_today
from services.buyer import buyer_number, buyer_on_paper, customer_as_buyer, require_number
from services.ledger import ADVANCES, RECEIVABLE, VAT_PAYABLE, post, post_money
from services.payment_settlement import drawer_branch, request_id_used, settle_invoice
from services.purchase_receipts import is_vat_registered


def _paisa(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


async def held_amount(conn, invoice_id: UUID) -> Decimal:
    return await conn.fetchval(
        "SELECT COALESCE(SUM(amount), 0) FROM tenant_data.invoice_advances"
        " WHERE invoice_id = $1 AND status = 'held'", invoice_id,
    )


async def _register_line(conn, ctx, invoice, *, form: str, number: str, text: str, amount, vat) -> None:
    """One line of the VAT sales register for money received, given back or taken off a sale."""
    buyer = dict(await buyer_on_paper(conn, invoice))
    await conn.execute(
        """
        INSERT INTO tenant_data.vat_sales_register_lines (
            tenant_id, mushak_form, invoice_no, invoice_date, buyer_name_en, description_en,
            qty, taxable_value, vat_amount, discount_amount, total_amount, buyer_name_bn, tin
        ) VALUES ($1, $2, $3, $4, $5, $6, 0, $7, $8, 0, $9, $10, $11)
        """,
        ctx.tenant_id, form, number, shop_today(), buyer.get("buyer_name_en"), text,
        amount - vat, vat, amount, buyer.get("buyer_name_bn"), buyer_number(buyer),
    )


async def take(conn, ctx, invoice, body, uid: UUID, branch) -> None:
    """Record one advance on a locked draft. A repeat of the same request does nothing."""
    earlier = await conn.fetchrow(
        "SELECT invoice_id, amount FROM tenant_data.invoice_advances WHERE request_id = $1", body.request_id
    )
    if earlier:
        if tuple(earlier) != (invoice["id"], body.amount):
            raise request_id_used()
        return
    if invoice["status"] != "draft":
        raise HTTPException(status_code=409, detail="Advances are taken on a draft. Take a payment instead")
    if not await is_vat_registered(conn, ctx.tenant_id):
        raise HTTPException(status_code=409, detail="Only a VAT registered shop takes advances here")
    held = await conn.fetchrow(
        """
        SELECT COALESCE(SUM(amount) FILTER (WHERE status = 'held'), 0) AS amount,
               COALESCE(SUM(vat_amount) FILTER (WHERE status = 'held'), 0) AS vat,
               count(*) AS number
        FROM tenant_data.invoice_advances WHERE invoice_id = $1
        """,
        invoice["id"],
    )
    total = invoice["total_amount"]
    if held["amount"] + body.amount > total:
        raise HTTPException(status_code=400, detail="The advances would be more than the sale")
    require_number(Decimal(str(total)), await customer_as_buyer(conn, invoice["customer_id"]))
    # Worked out on all the money held, so that the parts add up to the VAT of the sale.
    vat = max(Decimal("0"), _paisa((held["amount"] + body.amount) * invoice["total_vat"] / total) - held["vat"])
    number = f"{invoice['invoice_no']}-A{held['number'] + 1}"
    money_branch = await drawer_branch(conn, branch, invoice)
    advance_id = await conn.fetchval(
        """
        INSERT INTO tenant_data.invoice_advances (
            tenant_id, invoice_id, branch_id, advance_no, amount, vat_amount,
            payment_method, reference_no, request_id, received_by
        ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10) RETURNING id
        """,
        ctx.tenant_id, invoice["id"], money_branch, number, body.amount, vat,
        body.payment_method, body.reference_no, body.request_id, uid,
    )
    await _register_line(
        conn, ctx, invoice, form="6.3", number=number,
        text=f"Advance for invoice {invoice['invoice_no']}", amount=body.amount, vat=vat,
    )
    where = invoice["branch_id"] or money_branch
    await post_money(
        conn, ctx, ref_type="advance", ref_id=advance_id, method=body.payment_method, amount=body.amount,
        entry_date=shop_today(), against=ADVANCES, branch_id=where, money_branch_id=money_branch,
        created_by=uid, bank_account_id=body.bank_account_id,
    )
    await post(
        conn, ctx, ref_type="advance_vat", ref_id=advance_id, entry_date=shop_today(),
        branch_id=where, created_by=uid,
        lines=[(ADVANCES, vat, 0, f"VAT on advance {number}"), (VAT_PAYABLE, 0, vat, f"VAT on advance {number}")],
    )


async def give_back(conn, ctx, invoice, advance_id: UUID, body, uid: UUID, branch) -> None:
    """Return a held advance of a locked invoice, and take its VAT back with a 6.7 line."""
    advance = await conn.fetchrow(
        "SELECT * FROM tenant_data.invoice_advances WHERE id = $1 AND invoice_id = $2 FOR UPDATE",
        advance_id, invoice["id"],
    )
    if not advance:
        raise HTTPException(status_code=404, detail="Advance not found")
    if advance["return_request_id"] == body.request_id:
        return
    if advance["status"] != "held":
        raise HTTPException(status_code=409, detail="This advance is not held any more")
    money_branch = await drawer_branch(conn, branch, invoice)
    # As set_shift_fn does: money waits for a shift that is being closed.
    await conn.execute("SELECT pg_advisory_xact_lock(hashtextextended($1::uuid::text, 0))", ctx.tenant_id)
    await conn.execute(
        """
        UPDATE tenant_data.invoice_advances
        SET status = 'returned', return_method = $2, return_request_id = $3, returned_by = $4,
            returned_at = now(), return_shift_id = (
                SELECT id FROM tenant_data.shifts WHERE staff_id = $4 AND closed_at IS NULL
            )
        WHERE id = $1
        """,
        advance_id, body.payment_method, body.request_id, uid,
    )
    number, amount, vat = advance["advance_no"], advance["amount"], advance["vat_amount"]
    await _register_line(
        conn, ctx, invoice, form="6.7", number=f"{number}-R",
        text=f"Advance {number} given back", amount=-amount, vat=-vat,
    )
    where = invoice["branch_id"] or money_branch
    await post_money(
        conn, ctx, ref_type="advance_return", ref_id=advance_id, method=body.payment_method, amount=amount,
        entry_date=shop_today(), against=ADVANCES, branch_id=where, money_branch_id=money_branch,
        created_by=uid, refund=True, bank_account_id=body.bank_account_id,
    )
    await post(
        conn, ctx, ref_type="advance_return_vat", ref_id=advance_id, entry_date=shop_today(),
        branch_id=where, created_by=uid,
        lines=[(VAT_PAYABLE, vat, 0, f"Advance {number} given back"), (ADVANCES, 0, vat, f"Advance {number} given back")],
    )


async def apply(conn, ctx, invoice, uid: UUID, branch_id: UUID) -> list[tuple]:
    """Turn the held advances of a just issued invoice into payments of it.

    Returns the ledger lines of each, for the caller to post after the sale itself.
    """
    held = await conn.fetch(
        "SELECT * FROM tenant_data.invoice_advances WHERE invoice_id = $1 AND status = 'held'"
        " ORDER BY created_at, advance_no FOR UPDATE", invoice["id"],
    )
    journals = []
    for advance in held:
        number, amount, vat = advance["advance_no"], advance["amount"], advance["vat_amount"]
        settlement_id = await settle_invoice(
            conn, invoice["id"], amount, advance["payment_method"], "advance", uuid4(), uid, advance["reference_no"],
        )
        await conn.execute(
            "UPDATE tenant_data.invoice_advances SET status = 'applied', settlement_id = $2 WHERE id = $1",
            advance["id"], settlement_id,
        )
        await _register_line(
            conn, ctx, invoice, form="6.3", number=invoice["invoice_no"],
            text=f"Less advance {number}", amount=-amount, vat=-vat,
        )
        text = f"Advance {number} used on {invoice['invoice_no']}"
        journals.append((advance["id"], [
            (ADVANCES, amount - vat, 0, text), (VAT_PAYABLE, vat, 0, text), (RECEIVABLE, 0, amount, text),
        ]))
    return journals


async def post_applied(conn, ctx, journals: list[tuple], entry_date, branch_id: UUID, created_by) -> None:
    for advance_id, lines in journals:
        await post(
            conn, ctx, ref_type="advance_used", ref_id=advance_id, entry_date=entry_date,
            lines=lines, branch_id=branch_id, created_by=created_by,
        )
