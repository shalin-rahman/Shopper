"""Money taken on a draft sale, and its Mushak 6.3 (D53)."""
from __future__ import annotations

import io
from datetime import datetime
from decimal import Decimal
from uuid import UUID

import asyncpg
from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas

from core.clock import SHOP_TZ
from core.dependencies import BranchDep, ManagerDep, StaffDep
from core.tenant_context import TenantCtxDep
from schemas import InvoiceOut, InvoicePaymentCreate, ReturnRefund
from services import advances
from services.buyer import buyer_on_paper, number_line
from services.invoice_lines import _read_invoice
from services.payment_settlement import lock_invoice, request_id_used
from services.shop_print import draw_logo, footer_text, header_63
from services.statement_pdf import _Paper

router = APIRouter(prefix="/v1/tenant/invoices", tags=["invoices"])


class InvoiceAdvanceOut(BaseModel):
    id: UUID
    advance_no: str
    amount: Decimal
    vat_amount: Decimal
    payment_method: str
    reference_no: str | None = None
    # held, applied (taken off the sale when it was issued) or returned
    status: str
    return_method: str | None = None
    created_at: datetime
    returned_at: datetime | None = None


@router.get("/{id}/advances", response_model=list[InvoiceAdvanceOut])
async def list_advances(ctx: TenantCtxDep, id: UUID, _auth: StaffDep, branch: BranchDep):
    """The advances taken on a sale, returned ones included."""
    async with ctx.transaction() as conn:
        invoice = await conn.fetchrow("SELECT branch_id FROM tenant_data.invoices WHERE id = $1", id)
        if not invoice:
            raise HTTPException(status_code=404, detail="Invoice not found")
        if invoice["branch_id"]:
            await branch.check_access(conn, invoice["branch_id"])
        rows = await conn.fetch(
            "SELECT * FROM tenant_data.invoice_advances WHERE invoice_id = $1 ORDER BY created_at, advance_no", id
        )
    return [InvoiceAdvanceOut(**dict(row)) for row in rows]


@router.post("/{id}/advances", response_model=InvoiceOut, status_code=201)
async def take_advance(
    ctx: TenantCtxDep, id: UUID, body: InvoicePaymentCreate, auth: StaffDep, branch: BranchDep
):
    """Take money on a draft of a VAT registered shop. VAT on it is charged now."""
    try:
        async with ctx.transaction() as conn:
            invoice = await lock_invoice(conn, branch, id)
            await advances.take(conn, ctx, invoice, body, UUID(str(auth["uid"])), branch)
            return await _read_invoice(conn, id)
    except asyncpg.exceptions.UniqueViolationError:
        raise request_id_used()


@router.post("/{id}/advances/{advance_id}/return", response_model=InvoiceOut)
async def return_advance(
    ctx: TenantCtxDep, id: UUID, advance_id: UUID, body: ReturnRefund, auth: ManagerDep, branch: BranchDep
):
    """Give a held advance back. Its VAT is reversed with a Mushak 6.7 line."""
    try:
        async with ctx.transaction() as conn:
            invoice = await lock_invoice(conn, branch, id)
            await advances.give_back(conn, ctx, invoice, advance_id, body, UUID(str(auth["uid"])), branch)
            return await _read_invoice(conn, id)
    except asyncpg.exceptions.UniqueViolationError:
        raise request_id_used()


@router.get("/{id}/advances/{advance_id}/mushak", responses={200: {"content": {"application/pdf": {}}}})
async def get_advance_mushak_pdf(
    ctx: TenantCtxDep, id: UUID, advance_id: UUID, _auth: StaffDep, branch: BranchDep
):
    """The Mushak 6.3 of one advance."""
    async with ctx.transaction() as conn:
        invoice = await conn.fetchrow("SELECT * FROM tenant_data.invoices WHERE id = $1", id)
        advance = await conn.fetchrow(
            "SELECT * FROM tenant_data.invoice_advances WHERE id = $1 AND invoice_id = $2", advance_id, id
        )
        if not invoice or not advance:
            raise HTTPException(status_code=404, detail="Advance not found")
        if invoice["branch_id"]:
            await branch.check_access(conn, invoice["branch_id"])
        buyer = await buyer_on_paper(conn, invoice)
        settings = await conn.fetchrow(
            "SELECT * FROM platform.tenant_settings WHERE tenant_id = $1", ctx.tenant_id
        )
        shop_branch = await conn.fetchrow(
            "SELECT * FROM tenant_data.branches WHERE id = $1", invoice["branch_id"]
        )

    buf = io.BytesIO()
    page = canvas.Canvas(buf, pagesize=A4)
    width, height = A4
    paper = _Paper(False)  # names and addresses may be Bangla

    def place(text, y, size=10, **style):
        """Draw a line or more under `y` and return where the next may start."""
        block = paper.write(text, size, **style)
        _, tall = block.wrapOn(page, width - 2 * inch, height)
        block.drawOn(page, inch, y - tall)
        return y - tall - 4

    draw_logo(page, settings, inch, height - 1.2 * inch, inch, 0.7 * inch)
    page.setFont("Helvetica-Bold", 14)
    page.drawCentredString(width / 2, height - 0.7 * inch, (settings and settings["legal_title_en"]) or ctx.subdomain)
    y = height - 0.78 * inch
    for text in header_63(settings, shop_branch):
        y = place(text, y, 8, align=TA_CENTER)
    y = min(y, height - 1.4 * inch) - 12
    page.setFont("Helvetica-Bold", 16)
    page.drawCentredString(width / 2, y, "Mushak 6.3 - Tax Invoice")
    y -= 24
    for text in (
        f"Invoice No: {advance['advance_no']}",
        f"Date: {advance['created_at'].astimezone(SHOP_TZ).date().isoformat()}",
        f"Advance for invoice {invoice['invoice_no']}",
        buyer["buyer_name_en"] and f"Buyer: {buyer['buyer_name_en']}",
        buyer["buyer_address_en"] and f"Address: {buyer['buyer_address_en']}",
        number_line(buyer),
    ):
        if text:
            y = place(text, y)
    y -= 12
    for label, value in (
        ("Value before VAT", advance["amount"] - advance["vat_amount"]),
        ("VAT", advance["vat_amount"]),
        ("Received", advance["amount"]),
    ):
        y = place(f"{label}: {value:.2f}", y, 12)
    text = footer_text(settings)
    if text:
        place(text, y - 24, 9)
    page.showPage()
    page.save()
    return Response(content=buf.getvalue(), media_type="application/pdf")
