"""Quotations: priced offers that move no stock and post nothing until made into a sale (D55)."""
from __future__ import annotations

import json
from datetime import timedelta
from decimal import Decimal
from typing import Literal
from uuid import UUID

import asyncpg
from fastapi import APIRouter, HTTPException, Query, Response
from starlette.concurrency import run_in_threadpool

from core.clock import shop_today
from core.dependencies import BranchChoice, BranchDep, StaffDep
from core.tenant_context import TenantCtxDep
from routers.invoices import _create_invoice
from schemas import InvoiceCreate
from schemas.quotation import QuotationCreate, QuotationInvoice, QuotationOut
from services.invoice_lines import _calculate_invoice_totals, _money
from services.packs import find_pack, require_active
from services.payment_settlement import request_id_used
from services.quotation_pdf import quotation_pdf
from services.shop_print import at_branch
from services.stock import lock_products
from services.units import require_qty, round_bill, shop_rounding
from services.voids import Joined

router = APIRouter(prefix="/v1/tenant/quotations", tags=["quotations"])

_SELECT = """
    SELECT q.*, c.name_en AS customer_name_en, c.name_bn AS customer_name_bn, c.phone AS customer_phone,
           i.invoice_no, i.status AS invoice_status
    FROM tenant_data.quotations q
    LEFT JOIN tenant_data.customers c ON c.id = q.customer_id
    LEFT JOIN tenant_data.invoices i ON i.id = q.invoice_id
"""


def _out(row) -> QuotationOut:
    data = dict(row)
    data["lines"] = json.loads(data["lines"])
    sold = data["invoice_id"] is not None and data["invoice_status"] != "cancelled"
    data["expired"] = not sold and data["valid_until"] < shop_today()
    return QuotationOut(**data)


async def _read(conn, quotation_id: UUID, branch) -> QuotationOut:
    row = await conn.fetchrow(f"{_SELECT} WHERE q.id = $1", quotation_id)
    if not row:
        raise HTTPException(status_code=404, detail="Quotation not found")
    await branch.check_access(conn, row["branch_id"])
    return _out(row)


async def _next_no(conn, tenant_id) -> str:
    """`QT-<yyMMdd>-<n>`. Like the invoice's number: taken before the first audited insert."""
    today = shop_today()
    last = await conn.fetchval(
        """
        INSERT INTO tenant_data.quotation_counters AS c (tenant_id, day, last_no) VALUES ($1, $2, 1)
        ON CONFLICT (tenant_id, day) DO UPDATE SET last_no = c.last_no + 1
        RETURNING last_no
        """,
        tenant_id, today,
    )
    return f"QT-{today:%y%m%d}-{last}"


async def _quoted_line(conn, line, decimals: int) -> dict:
    """The line as it will be printed, checked as an invoice's line is."""
    product = pack = None
    if line.product_id:
        product = await conn.fetchrow(
            "SELECT name_en, name_bn, unit FROM tenant_data.products WHERE id = $1 AND is_active", line.product_id
        )
        if not product:
            raise HTTPException(status_code=400, detail=f"Product {line.product_id} is missing or inactive")
    qty, price = line.qty, line.unit_price
    if line.pack_id:
        pack = await find_pack(conn, line.product_id, line.pack_id)
        require_active(pack)
        qty, price = line.pack_qty * pack["factor"], line.pack_price
    require_qty(product["unit"] if product else None, qty)
    return {
        "description": line.description,
        "name_en": product["name_en"] if product else None,
        "name_bn": product["name_bn"] if product else None,
        "unit": product["unit"] if product else None,
        "qty": qty,
        "pack_id": line.pack_id,
        "pack_qty": line.pack_qty if pack else None,
        "pack_name_en": pack["name_en"] if pack else None,
        "pack_name_bn": pack["name_bn"] if pack else None,
        "price": price,
        "vat_rate_pct": line.vat_rate_pct,
        "amount": line.amount(decimals),
    }


@router.get("", response_model=list[QuotationOut])
async def list_quotations(
    ctx: TenantCtxDep,
    _auth: StaffDep,
    branch: BranchDep,
    status: Literal["open", "expired", "invoiced"] | None = None,
    limit: int = Query(default=100, ge=1, le=200),
):
    async with ctx.transaction() as conn:
        rows = await conn.fetch(
            f"""
            {_SELECT}
            WHERE ($1::uuid IS NULL OR q.branch_id = $1)
              AND ($2::text IS NULL OR $2 = CASE WHEN i.status <> 'cancelled' THEN 'invoiced'
                                                 WHEN q.valid_until < $3 THEN 'expired' ELSE 'open' END)
            ORDER BY q.created_at DESC LIMIT $4
            """,
            await branch.limited_to(conn), status, shop_today(), limit,
        )
    return [_out(row) for row in rows]


@router.post("", response_model=QuotationOut, status_code=201)
async def create_quotation(ctx: TenantCtxDep, body: QuotationCreate, auth: StaffDep, branch: BranchDep):
    """Save an offer. Nothing is sold, reserved or posted."""
    try:
        async with ctx.transaction() as conn:
            done = await conn.fetchrow(
                "SELECT id, body FROM tenant_data.quotations WHERE tenant_id = $1 AND request_id = $2",
                ctx.tenant_id, body.request_id,
            )
            asked = body.model_dump_json(exclude_unset=True, exclude={"request_id"})
            if done:
                quotation = await _read(conn, done["id"], branch)
                if json.loads(done["body"]) != json.loads(asked):
                    raise request_id_used()
                return quotation
            decimals = await shop_rounding(conn, ctx.tenant_id)
            # The same sums as the invoice made from it.
            _, total_vat, exact, _ = _calculate_invoice_totals(
                body.lines, _money(body.discount), decimals.sale_line, decimals.prices_include_vat
            )
            total, rounding = round_bill(exact, decimals.bill_total)
            lines = [await _quoted_line(conn, line, decimals.sale_line) for line in body.lines]
            if body.customer_id and not await conn.fetchval(
                "SELECT 1 FROM tenant_data.customers WHERE id = $1", body.customer_id
            ):
                raise HTTPException(status_code=404, detail="Customer not found")
            if body.salesperson_id and not await conn.fetchval(
                "SELECT 1 FROM tenant_data.staff WHERE id = $1 AND is_active", body.salesperson_id
            ):
                raise HTTPException(status_code=404, detail="Salesperson not found")
            shop = await conn.fetchrow(
                "SELECT quotation_days, invoice_terms FROM platform.tenant_settings WHERE tenant_id = $1",
                ctx.tenant_id,
            )
            terms = body.terms if "terms" in body.model_fields_set else shop and shop["invoice_terms"]
            branch_id = await branch.resolve(conn)
            number = await _next_no(conn, ctx.tenant_id)
            quotation_id = await conn.fetchval(
                """
                INSERT INTO tenant_data.quotations (
                    tenant_id, request_id, quotation_no, branch_id, customer_id, body, lines, prices_include_vat,
                    subtotal, discount, total_vat, rounding, total_amount, terms, valid_until, created_by,
                    sale_line_decimals, bill_total_decimals
                ) VALUES ($1, $2, $3, $4, $5, $6::jsonb, $7::jsonb, $8, $9, $10, $11, $12, $13, $14, $15, $16, $17, $18)
                RETURNING id
                """,
                ctx.tenant_id, body.request_id, number, branch_id, body.customer_id,
                asked,
                json.dumps(lines, default=str), decimals.prices_include_vat,
                sum((line["amount"] for line in lines), Decimal("0")), _money(body.discount),
                total_vat, rounding, total, terms,
                shop_today() + timedelta(days=shop["quotation_days"] if shop else 7), UUID(str(auth["uid"])),
                decimals.sale_line, decimals.bill_total,
            )
            return await _read(conn, quotation_id, branch)
    except asyncpg.exceptions.UniqueViolationError:
        raise request_id_used()


@router.get("/{quotation_id}", response_model=QuotationOut)
async def get_quotation(ctx: TenantCtxDep, quotation_id: UUID, _auth: StaffDep, branch: BranchDep):
    async with ctx.transaction() as conn:
        return await _read(conn, quotation_id, branch)


@router.get("/{quotation_id}/pdf")
async def get_quotation_pdf(
    ctx: TenantCtxDep, quotation_id: UUID, _auth: StaffDep, branch: BranchDep, lang: Literal["en", "bn"] = "en",
):
    async with ctx.transaction() as conn:
        quotation = await _read(conn, quotation_id, branch)
        settings = await conn.fetchrow("SELECT * FROM platform.tenant_settings WHERE tenant_id = $1", ctx.tenant_id)
        at = await conn.fetchrow("SELECT * FROM tenant_data.branches WHERE id = $1", quotation.branch_id)
    content = await run_in_threadpool(
        quotation_pdf, quotation, at_branch(settings, at), ctx.subdomain or "", lang == "bn"
    )
    return Response(
        content=content, media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{quotation.quotation_no}.pdf"'},
    )


@router.post("/{quotation_id}/invoice", response_model=QuotationOut)
async def make_invoice(
    ctx: TenantCtxDep, quotation_id: UUID, body: QuotationInvoice, auth: StaffDep, branch: BranchDep,
):
    """One draft sale at the quoted prices. Asking again returns the same one, unless that sale was cancelled."""
    async with ctx.transaction() as conn:
        row = await conn.fetchrow("SELECT * FROM tenant_data.quotations WHERE id = $1 FOR UPDATE", quotation_id)
        if not row:
            raise HTTPException(status_code=404, detail="Quotation not found")
        await branch.check_access(conn, row["branch_id"])
        if row["invoice_id"] and await conn.fetchval(
            "SELECT status <> 'cancelled' FROM tenant_data.invoices WHERE id = $1", row["invoice_id"]
        ):
            return await _read(conn, quotation_id, branch)
        if row["valid_until"] < shop_today() and not body.accept_expired:
            raise HTTPException(status_code=409, detail="This quotation has expired. Confirm that its prices still stand")
        sale = InvoiceCreate(**json.loads(row["body"]) | {"terms": row["terms"]})
        sale.notes = sale.notes or row["quotation_no"]
        # Before the invoice's first audited insert, as for any sale.
        await lock_products(conn, [line.product_id for line in sale.lines if line.product_id])
        invoice = await _create_invoice(
            Joined(ctx, conn), sale, auth, BranchChoice(row["branch_id"], branch.staff_uid),
            prices_include_vat=row["prices_include_vat"],
            # Rounded as on the day it was offered, or the bill would differ from the paper.
            decimals=(await shop_rounding(conn, ctx.tenant_id))._replace(
                sale_line=row["sale_line_decimals"], bill_total=row["bill_total_decimals"]
            ),
        )
        await conn.execute(
            "UPDATE tenant_data.quotations SET invoice_id = $2 WHERE id = $1", quotation_id, invoice.id
        )
        return await _read(conn, quotation_id, branch)
