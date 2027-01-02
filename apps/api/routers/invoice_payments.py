"""Payments, refunds, checkout links and papers of an invoice."""
from __future__ import annotations

from uuid import UUID
from datetime import datetime, timedelta
from decimal import Decimal

import io

import asyncpg
import qrcode
from fastapi import APIRouter, HTTPException, Query, Response
from pydantic import BaseModel, Field
from reportlab.pdfgen import canvas
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import inch

from schemas import CheckoutLinkOut, InvoiceOut, InvoicePaymentCreate, InvoiceRefundCreate
from schemas.customer import CounterMethod
from core.clock import shop_today
from core.storefront_url import tenant_storefront_url
from core.tenant_context import TenantCtxDep
from core.dependencies import AdminDep, BranchDep, ManagerDep, SettingsDep, StaffDep
from services import bangla_qr, voids
from services.buyer import buyer_on_paper, number_line, refuse_opening
from services.checkout_link import new_checkout_link
from services.invoice_lines import _earlier_refund, _insert_refund, _read_invoice
from services.ledger import RECEIVABLE, post_money
from services.packs import PAPER_LINES, paper_price, paper_qty
from services.payment_settlement import (
    drawer_branch,
    lock_invoice,
    refund_due,
    request_id_used,
    reverse_settlement,
    settle_invoice,
)
from services.shop_print import draw_logo, footer_text, header_63, payment_lines
from services.statement_pdf import _Paper

router = APIRouter(prefix="/v1/tenant/invoices", tags=["invoices"])


@router.post("/{id}/payments", response_model=InvoiceOut, status_code=201)
async def take_payment(
    ctx: TenantCtxDep, id: UUID, body: InvoicePaymentCreate, auth: StaffDep, branch: BranchDep
):
    """Record money taken at the counter for an invoice."""
    try:
        async with ctx.transaction() as conn:
            invoice = await lock_invoice(conn, branch, id)
            uid = UUID(str(auth["uid"]))
            settlement_id = await settle_invoice(
                conn, id, body.amount, body.payment_method, "counter", body.request_id, uid, body.reference_no,
            )
            if settlement_id:
                await post_money(
                    conn, ctx, ref_type="payment", ref_id=settlement_id, method=body.payment_method,
                    amount=body.amount, entry_date=shop_today(), against=RECEIVABLE, branch_id=invoice["branch_id"],
                    money_branch_id=await drawer_branch(conn, branch, invoice), created_by=uid,
                    bank_account_id=body.bank_account_id,
                )
            return await _read_invoice(conn, id)
    except asyncpg.exceptions.UniqueViolationError:
        # Two invoices sent the same request id at the same moment.
        raise request_id_used()


class InvoicePaymentOut(BaseModel):
    id: UUID
    invoice_id: UUID
    amount: Decimal
    payment_method: str
    source: str
    status: str
    reference_no: str | None
    collection_id: UUID | None
    created_at: datetime
    voided_at: datetime | None
    void_reason: str | None
    voided_by_name: str | None
    replaces_id: UUID | None


class PaymentEdit(voids.VoidRequest):
    amount: Decimal | None = Field(default=None, gt=0, max_digits=18, decimal_places=2)
    payment_method: CounterMethod | None = None
    bank_account_id: UUID | None = None
    reference_no: str | None = Field(default=None, max_length=128)


# A payment taken as a collection is cancelled with its collection, so its reason is read from there.
_PAYMENTS = """
    SELECT s.id, s.invoice_id, s.amount, s.payment_method, s.source, s.status, s.reference_no,
           s.collection_id, s.created_at, s.replaces_id,
           COALESCE(s.voided_at, c.voided_at) AS voided_at,
           COALESCE(s.void_reason, c.void_reason) AS void_reason,
           (SELECT full_name FROM tenant_data.staff WHERE id = COALESCE(s.voided_by, c.voided_by))
               AS voided_by_name
    FROM tenant_data.invoice_settlements s
    LEFT JOIN tenant_data.customer_collections c ON c.id = s.collection_id
"""


@router.get("/{id}/payments", response_model=list[InvoicePaymentOut])
async def list_payments(ctx: TenantCtxDep, id: UUID, _auth: StaffDep, branch: BranchDep):
    """The money recorded on an invoice, cancelled entries included."""
    async with ctx.transaction() as conn:
        invoice = await conn.fetchrow("SELECT branch_id FROM tenant_data.invoices WHERE id = $1", id)
        if not invoice:
            raise HTTPException(status_code=404, detail="Invoice not found")
        if invoice["branch_id"]:
            await branch.check_access(conn, invoice["branch_id"])
        rows = await conn.fetch(_PAYMENTS + " WHERE s.invoice_id = $1 ORDER BY s.created_at, s.id", id)
    return [InvoicePaymentOut(**dict(row)) for row in rows]


def _lock_of(branch, settlement_id: UUID):
    """The payment's invoice is locked before the payment."""

    async def lock(conn):
        invoice_id = await conn.fetchval(
            "SELECT invoice_id FROM tenant_data.invoice_settlements WHERE id = $1", settlement_id
        )
        if invoice_id:
            await lock_invoice(conn, branch, invoice_id)

    return lock


async def _undo_payment(conn, settlement) -> None:
    if settlement["source"] not in ("counter", "collection"):
        raise HTTPException(status_code=409, detail="This payment is given back with a refund")
    if settlement["status"] != "completed":
        raise HTTPException(status_code=409, detail="This entry was already cancelled or changed")
    await reverse_settlement(conn, settlement)


@router.post("/payments/{settlement_id}/void", response_model=InvoicePaymentOut)
async def void_payment(
    ctx: TenantCtxDep, settlement_id: UUID, body: voids.VoidRequest, auth: ManagerDep, branch: BranchDep
):
    """Cancel a payment taken at the counter; the invoice is due again."""
    async with ctx.transaction() as conn:
        await voids.void(
            voids.Joined(ctx, conn), "invoice_settlements", settlement_id, auth, body,
            ref_type="payment", lock=_lock_of(branch, settlement_id), undo=_undo_payment,
        )
        row = await conn.fetchrow(_PAYMENTS + " WHERE s.id = $1", settlement_id)
    return InvoicePaymentOut(**dict(row))


@router.patch("/payments/{settlement_id}", response_model=InvoicePaymentOut, status_code=201)
async def edit_payment(
    ctx: TenantCtxDep, settlement_id: UUID, body: PaymentEdit, auth: AdminDep, branch: BranchDep
):
    """Correct a counter payment: the old one is cancelled and a new one recorded on the same date."""
    uid = UUID(str(auth["uid"]))

    async def save(_joined, conn, old):
        if old["source"] != "counter":
            raise HTTPException(status_code=409, detail="Correct this payment on its collection")
        invoice = await conn.fetchrow("SELECT * FROM tenant_data.invoices WHERE id = $1", old["invoice_id"])
        values = voids.given(body, old, "amount", "payment_method", "reference_no")
        bank, money_branch = await voids.old_money(conn, "payment", old["id"], "debit")
        if body.bank_account_id or values["payment_method"] != old["payment_method"]:
            bank = body.bank_account_id
        new_id = await settle_invoice(
            conn, old["invoice_id"], values["amount"], values["payment_method"], "counter",
            body.request_id, uid, values["reference_no"] or None,
        )
        if not new_id:
            raise request_id_used()
        await conn.execute(
            "UPDATE tenant_data.invoice_settlements SET created_at = $2 WHERE id = $1", new_id, old["created_at"]
        )
        await post_money(
            conn, ctx, ref_type="payment", ref_id=new_id, method=values["payment_method"],
            amount=values["amount"], entry_date=await voids.old_date(conn, "payment", old["id"]),
            against=RECEIVABLE, branch_id=invoice["branch_id"],
            money_branch_id=money_branch or await drawer_branch(conn, branch, invoice), created_by=uid,
            bank_account_id=bank,
        )
        return new_id

    try:
        async with ctx.transaction() as conn:
            new = await voids.edit(
                voids.Joined(ctx, conn), "invoice_settlements", settlement_id, auth, body,
                ref_type="payment", save=save, lock=_lock_of(branch, settlement_id), undo=_undo_payment,
            )
            row = await conn.fetchrow(_PAYMENTS + " WHERE s.id = $1", new["id"])
        return InvoicePaymentOut(**dict(row))
    except asyncpg.exceptions.UniqueViolationError:
        raise request_id_used()


@router.post("/{id}/refunds", response_model=InvoiceOut, status_code=201)
async def refund_invoice(
    ctx: TenantCtxDep, id: UUID, body: InvoiceRefundCreate, auth: StaffDep, branch: BranchDep
):
    """Record money given back at the counter, at most what the shop holds above the invoice total."""
    try:
        async with ctx.transaction() as conn:
            invoice = await lock_invoice(conn, branch, id)
            if not await _earlier_refund(conn, body.request_id, id):
                if body.amount > refund_due(invoice):
                    raise HTTPException(status_code=400, detail="Refund exceeds what is due back to the customer")
                await _insert_refund(conn, ctx, invoice, body.amount, body, auth, branch, note=body.note)
            return await _read_invoice(conn, id)
    except asyncpg.exceptions.UniqueViolationError:
        raise request_id_used()


async def _check_payable(conn, branch: BranchDep, id: UUID) -> None:
    """A customer link only makes sense once the invoice is issued and not cancelled."""
    row = await conn.fetchrow("SELECT id, status, branch_id FROM tenant_data.invoices WHERE id = $1", id)
    if not row:
        raise HTTPException(status_code=404, detail="Invoice not found")
    if row["branch_id"]:
        await branch.check_access(conn, row["branch_id"])
    if row["status"] in ("draft", "cancelled"):
        raise HTTPException(status_code=409, detail=f"A {row['status']} invoice cannot be paid")


@router.post("/{id}/checkout-link", response_model=CheckoutLinkOut)
async def create_checkout_link(
    ctx: TenantCtxDep, id: UUID, settings: SettingsDep, _auth: StaffDep, branch: BranchDep
):
    """Signed link a customer can use to view and pay this invoice."""
    async with ctx.transaction() as conn:
        await _check_payable(conn, branch, id)
    token, expires, path = new_checkout_link(ctx.tenant_id, id, settings.jwt_secret_key)
    return CheckoutLinkOut(invoice_id=id, token=token, expires=expires, path=path)


@router.get("/{id}/qr", responses={200: {"content": {"image/png": {}}}})
async def get_invoice_qr(
    ctx: TenantCtxDep, id: UUID, settings: SettingsDep, _auth: StaffDep, branch: BranchDep
):
    async with ctx.transaction() as conn:
        await _check_payable(conn, branch, id)

    # The QR opens the signed checkout page. It must not carry gateway keys:
    # anyone holding the printed invoice can read it.
    base_url = tenant_storefront_url(settings.storefront_public_base_url, ctx.subdomain)
    # A printed invoice is kept for weeks, so its link lasts longer than a screen link.
    _, _, path = new_checkout_link(
        ctx.tenant_id, id, settings.jwt_secret_key, timedelta(days=settings.printed_checkout_link_days)
    )
    return _qr_png(f"{base_url.rstrip('/')}{path}")


def _qr_png(text: str) -> Response:
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=4,
    )
    qr.add_data(text)
    qr.make(fit=True)

    img = qr.make_image(fill_color="black", back_color="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return Response(content=buf.getvalue(), media_type="image/png")


@router.get(
    "/{id}/bangla-qr",
    responses={200: {"content": {"image/png": {}}}, 204: {"description": "The shop has no Bangla QR, or nothing is due"}},
)
async def get_invoice_bangla_qr(
    ctx: TenantCtxDep, id: UUID, _auth: StaffDep, branch: BranchDep,
    amount: Decimal | None = Query(default=None, gt=0, max_digits=18, decimal_places=2),
):
    """The shop's Bangla QR with what is due, or with a smaller `amount`. Staff confirm the payment themselves."""
    async with ctx.transaction() as conn:
        await _check_payable(conn, branch, id)
        row = await conn.fetchrow(
            """
            SELECT i.balance_due, s.bangla_qr FROM tenant_data.invoices i
            JOIN platform.tenant_settings s ON s.tenant_id = i.tenant_id WHERE i.id = $1
            """, id,
        )
    due = round(row["balance_due"], 2) if row else Decimal(0)
    if due <= 0 or not row["bangla_qr"]:
        return Response(status_code=204)
    return _qr_png(bangla_qr.with_amount(row["bangla_qr"], min(amount or due, due)))


@router.get("/{id}/mushak", responses={200: {"content": {"application/pdf": {}}}})
async def get_invoice_mushak_pdf(ctx: TenantCtxDep, id: UUID, _auth: StaffDep, branch: BranchDep):
    async with ctx.transaction() as conn:
        invoice_row = await conn.fetchrow(
            "SELECT * FROM tenant_data.invoices WHERE id = $1", id
        )
        if not invoice_row:
            raise HTTPException(status_code=404, detail="Invoice not found")
        if invoice_row["branch_id"]:
            await branch.check_access(conn, invoice_row["branch_id"])
        refuse_opening(invoice_row)
        buyer = await buyer_on_paper(conn, invoice_row)

        line_rows = await conn.fetch(PAPER_LINES, id)

        tenant_settings = await conn.fetchrow(
            "SELECT * FROM platform.tenant_settings WHERE tenant_id = $1", ctx.tenant_id
        )
        branch_row = await conn.fetchrow(
            "SELECT * FROM tenant_data.branches WHERE id = $1", invoice_row.get("branch_id")
        )

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    width, height = A4
    # Names, addresses and items may be Bangla, and long text wraps.
    paper = _Paper(False)

    def place(text, x, y, wide, size=10):
        """Draw with the first line's baseline at y; return the height it took."""
        block = paper.write(text, size)
        _, tall = block.wrapOn(c, wide, height)
        block.drawOn(c, x, y + size - tall)
        return tall

    # Header: the shop, then Mushak 6.3
    draw_logo(c, tenant_settings, 1 * inch, height - 1.2 * inch, 1 * inch, 0.7 * inch)
    tenant_name = tenant_settings['legal_title_en'] if tenant_settings and tenant_settings.get('legal_title_en') else ctx.subdomain
    c.setFont("Helvetica-Bold", 14)
    c.drawCentredString(width / 2.0, height - 0.7 * inch, tenant_name)
    # A long header line wraps clear of the logo.
    y = height - 0.78 * inch
    for text in header_63(tenant_settings, branch_row):
        line = paper.write(text, 8, align=TA_CENTER)
        _, tall = line.wrapOn(c, width - 4 * inch, height)
        y -= tall
        line.drawOn(c, 2 * inch, y)
    # Everything below the header moves down when the header is long.
    top = min(height - 1.6 * inch, y - 0.2 * inch)
    c.setFont("Helvetica-Bold", 16)
    c.drawCentredString(width / 2.0, top, "Mushak 6.3 - Tax Invoice")
    c.setFont("Helvetica", 12)
    c.drawString(1 * inch, top - 0.4 * inch, f"Invoice No: {invoice_row['invoice_no']}")

    c.setFont("Helvetica", 10)
    y = top - 0.6 * inch
    for text in (
        buyer["buyer_name_en"] and f"Buyer: {buyer['buyer_name_en']}",
        buyer["buyer_address_en"] and f"Address: {buyer['buyer_address_en']}",
        number_line(buyer),
    ):
        if text:
            y -= max(0.18 * inch, place(text, 1 * inch, y, width - 2 * inch))

    # Lines
    y -= 0.3 * inch
    c.setFont("Helvetica-Bold", 10)
    c.drawString(1 * inch, y, "Description")
    c.drawString(4 * inch, y, "Qty")
    c.drawString(5 * inch, y, "Unit Price")
    c.drawString(6 * inch, y, "VAT")
    c.drawString(7 * inch, y, "Total")
    
    y -= 0.2 * inch
    c.setFont("Helvetica", 10)
    for lr in line_rows:
        if y < 1 * inch:
            c.showPage()
            c.setFont("Helvetica", 10)
            y = height - 1 * inch
        tall = max(
            place(str(lr['description']), 1 * inch, y, 2.9 * inch),
            place(paper_qty(lr), 4 * inch, y, 0.95 * inch),
        )
        c.drawString(5 * inch, y, str(paper_price(lr)))
        c.drawString(6 * inch, y, str(lr['vat_amount']))
        c.drawString(7 * inch, y, str(lr['line_total']))
        y -= max(0.2 * inch, tall)
    
    # Totals
    if y < 2.5 * inch:
        c.showPage()
        y = height - 0.6 * inch
    y -= 0.4 * inch
    c.setFont("Helvetica-Bold", 12)
    c.drawString(4 * inch, y, "Subtotal:")
    c.drawString(6 * inch, y, str(invoice_row['subtotal']))
    
    y -= 0.2 * inch
    c.drawString(4 * inch, y, "Total VAT:")
    c.drawString(6 * inch, y, str(invoice_row['total_vat']))
    
    if invoice_row.get('rounding'):
        y -= 0.2 * inch
        c.drawString(4 * inch, y, "Rounding:")
        c.drawString(6 * inch, y, f"{invoice_row['rounding']:.2f}")

    y -= 0.2 * inch
    c.drawString(4 * inch, y, "Total Amount:")
    c.drawString(6 * inch, y, str(invoice_row['total_amount']))

    y -= 0.2 * inch
    c.drawString(4 * inch, y, "Amount Paid:")
    c.drawString(6 * inch, y, str(invoice_row['amount_paid']))

    y -= 0.2 * inch
    c.drawString(4 * inch, y, "Balance Due:")
    c.drawString(6 * inch, y, str(invoice_row['balance_due']))

    y -= 0.4 * inch
    for text in [*payment_lines(tenant_settings), footer_text(tenant_settings)]:
        if not text:
            continue
        if y < 0.5 * inch:
            c.showPage()
            y = height - 1 * inch
        y -= max(0.16 * inch, place(text, 1 * inch, y, width - 2 * inch, 9))

    c.showPage()
    c.save()
    
    return Response(content=buf.getvalue(), media_type="application/pdf")
