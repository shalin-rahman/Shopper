"""VAT deducted at source: record it, issue the Mushak 6.6 certificate, and the register (D55).

The deduction is a supplier payment that credits VAT payable instead of money. So it lowers what
the shop owes the supplier, and it is cancelled like any other supplier payment.
"""
from __future__ import annotations

import json
from datetime import date
from decimal import Decimal
from uuid import UUID

import asyncpg
from fastapi import APIRouter, HTTPException, Query, Response
from starlette.concurrency import run_in_threadpool

from core.clock import fiscal_year, shop_today
from core.dependencies import AccountantDep, BranchDep
from core.modules import require_module
from core.tax_numbers import tax_number
from core.tenant_context import TenantCtxDep
from routers.procurement import _save_supplier_payment
from schemas.vat_deduction import (
    CertificateIssue,
    DeductionCandidate,
    VatDeductionCreate,
    VatDeductionOut,
    VatDeductionPage,
    VatDeductionPayment,
    VatDeductionTotals,
)
from services.ledger import VAT_PAYABLE
from services.mushak66_pdf import mushak66_pdf
from services.payment_settlement import once_per_request, request_id_used
from services.purchase_receipts import is_vat_registered
from services.report_files import FileFormat, Lang, report_file
from services.shop_print import at_branch
from services.voids import Joined

router = APIRouter(
    prefix="/v1/tenant/vat-deductions", tags=["vat-deductions"], dependencies=[require_module("procurement")]
)

_PAGE = 50
_SELECT = """
    SELECT d.*, p.payment_no, p.voided_at IS NOT NULL AS cancelled, o.po_no
    FROM tenant_data.vat_deductions d
    JOIN tenant_data.supplier_payments p ON p.id = d.payment_id
    LEFT JOIN tenant_data.purchase_orders o ON o.id = d.po_id
"""
# What is already kept back on a supplier's invoice. An invoice number comes back in a later year.
_DEDUCTIONS = """
    FROM tenant_data.vat_deductions d
    JOIN tenant_data.supplier_payments p ON p.id = d.payment_id AND p.voided_at IS NULL
    CROSS JOIN LATERAL jsonb_array_elements(d.lines) l
    WHERE d.supplier_id = {supplier} AND lower(l->>'invoice_no') = lower(btrim({number}))
      AND date_part('year', (l->>'invoice_date')::date - interval '6 months')
          = date_part('year', {day}::date - interval '6 months')
"""
_DEDUCTED = "SELECT COALESCE(SUM((l->>'deducted')::numeric), 0)" + _DEDUCTIONS


async def _next_no(conn, tenant_id: UUID, kind: str, prefix: str) -> str:
    """`VDS-2026-27-0001`. Taken before the first audited insert."""
    year = fiscal_year(shop_today())
    last = await conn.fetchval(
        """
        INSERT INTO tenant_data.vat_deduction_counters AS c (tenant_id, kind, fiscal_year, last_no)
        VALUES ($1, $2, $3, 1)
        ON CONFLICT (tenant_id, kind, fiscal_year) DO UPDATE SET last_no = c.last_no + 1
        RETURNING last_no
        """,
        tenant_id, kind, year,
    )
    return f"{prefix}-{year}-{(year + 1) % 100:02d}-{last:04d}"


def _out(row) -> VatDeductionOut:
    return VatDeductionOut(**{**dict(row), "lines": json.loads(row["lines"])})


async def _read(conn, deduction_id: UUID, branch) -> VatDeductionOut:
    row = await conn.fetchrow(f"{_SELECT} WHERE d.id = $1", deduction_id)
    if not row:
        raise HTTPException(status_code=404, detail="VAT deduction not found")
    await branch.check_access(conn, row["branch_id"])
    return _out(row)


@router.post("", response_model=VatDeductionOut, status_code=201)
async def record_deduction(ctx: TenantCtxDep, body: VatDeductionCreate, auth: AccountantDep, branch: BranchDep):
    """Keep back VAT from what the shop owes a supplier."""
    try:
        return await once_per_request(body.request_id, lambda: _record(ctx, body, auth, branch))
    except asyncpg.exceptions.UniqueViolationError:
        raise HTTPException(status_code=409, detail="Supplier payment number already exists")


async def _record(ctx, body: VatDeductionCreate, auth, branch) -> VatDeductionOut:
    async with ctx.transaction() as conn:
        # Locked in the order of every supplier payment. A repeat waits here for the first one.
        if body.po_id:
            await conn.fetchval("SELECT id FROM tenant_data.purchase_orders WHERE id = $1 FOR UPDATE", body.po_id)
        supplier = await conn.fetchrow(
            "SELECT id, name_en, name_bn, bin FROM tenant_data.suppliers WHERE id = $1 FOR NO KEY UPDATE",
            body.supplier_id,
        )
        if not supplier:
            raise HTTPException(status_code=404, detail="Supplier not found")
        done = await conn.fetchval("SELECT id FROM tenant_data.vat_deductions WHERE request_id = $1", body.request_id)
        if done:
            saved = await _read(conn, done, branch)
            if (saved.supplier_id, saved.po_id, saved.lines) != (body.supplier_id, body.po_id, body.lines):
                raise request_id_used()
            return saved

        if not await is_vat_registered(conn, ctx.tenant_id):
            raise HTTPException(status_code=409, detail="Only a VAT-registered shop deducts VAT at source")
        try:
            supplier_bin = tax_number("BIN", supplier["bin"])
        except ValueError:
            supplier_bin = None
        if not supplier_bin:
            raise HTTPException(
                status_code=409, detail="Enter the supplier's BIN first. Mushak 6.6 is only for a VAT-registered supplier"
            )
        for line in body.lines:
            if line.invoice_date > shop_today():
                raise HTTPException(status_code=400, detail=f"The date of invoice {line.invoice_no} is in the future")
            before = await conn.fetchrow(
                "SELECT COALESCE(SUM((l->>'deducted')::numeric), 0) AS deducted, max((l->>'vat')::numeric) AS vat"
                + _DEDUCTIONS.format(supplier="$1", number="$2", day="$3"),
                body.supplier_id, line.invoice_no, line.invoice_date,
            )
            if before["vat"] not in (None, line.vat):
                raise HTTPException(
                    status_code=409,
                    detail=f"Invoice {line.invoice_no} was entered before with VAT {before['vat']:.2f}",
                )
            if before["deducted"] + line.deducted > line.vat:
                raise HTTPException(
                    status_code=409, detail=f"{before['deducted']:.2f} is already deducted on invoice {line.invoice_no}"
                )

        branch_id = await branch.resolve(conn)
        number = await _next_no(conn, ctx.tenant_id, "payment", "VD")
        total = sum((line.deducted for line in body.lines), Decimal("0"))
        payment = await _save_supplier_payment(
            Joined(ctx, conn),
            VatDeductionPayment(
                supplier_id=body.supplier_id, po_id=body.po_id, payment_no=number, amount=total,
                request_id=body.request_id,
            ),
            auth, branch, branch_id=branch_id, credit=VAT_PAYABLE,
        )
        deduction_id = await conn.fetchval(
            """
            INSERT INTO tenant_data.vat_deductions (
                tenant_id, request_id, payment_id, supplier_id, po_id, branch_id, deducted_on, supplier_name_en,
                supplier_name_bn, supplier_bin, lines, total_value, total_vat, total_deducted, created_by
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11::jsonb, $12, $13, $14, $15)
            RETURNING id
            """,
            ctx.tenant_id, body.request_id, payment["id"], body.supplier_id, body.po_id, branch_id, shop_today(),
            supplier["name_en"], supplier["name_bn"], supplier_bin,
            json.dumps([line.model_dump(mode="json") for line in body.lines]),
            sum(line.value for line in body.lines), sum(line.vat for line in body.lines), total,
            UUID(str(auth["uid"])),
        )
        return await _read(conn, deduction_id, branch)


@router.get("/candidates", response_model=list[DeductionCandidate])
async def deduction_candidates(ctx: TenantCtxDep, supplier_id: UUID, _auth: AccountantDep, branch: BranchDep):
    """The supplier's last invoices with VAT, to fill in the form from."""
    async with ctx.transaction() as conn:
        rows = await conn.fetch(
            f"""
            SELECT r.id AS receipt_id, r.po_id, o.po_no, r.supplier_invoice_no AS invoice_no,
                   r.supplier_invoice_date AS invoice_date, round(SUM(l.goods_value + l.vat_amount), 2) AS value,
                   round(SUM(l.vat_amount), 2) AS vat,
                   ({_DEDUCTED.format(supplier="$1", number="r.supplier_invoice_no",
                                      day="r.supplier_invoice_date")}) AS already_deducted
            FROM tenant_data.purchase_receipts r
            JOIN tenant_data.purchase_orders o ON o.id = r.po_id
            JOIN tenant_data.purchase_receipt_lines l ON l.receipt_id = r.id
            WHERE o.supplier_id = $1 AND ($2::uuid IS NULL OR r.branch_id = $2)
            GROUP BY r.id, o.po_no
            HAVING SUM(l.vat_amount) > 0
            ORDER BY r.supplier_invoice_date DESC, r.created_at DESC
            LIMIT 50
            """,
            supplier_id, await branch.limited_to(conn),
        )
        return [DeductionCandidate(**dict(row)) for row in rows]


@router.get("", response_model=VatDeductionPage)
async def deduction_register(
    ctx: TenantCtxDep,
    auth: AccountantDep,
    branch: BranchDep,
    date_from: date,
    date_to: date,
    page: int = Query(1, ge=1),
    format: FileFormat = "json",
    lang: Lang = "en",
):
    """Deductions of a period by the day of the deduction. Cancelled ones are listed but not added up."""
    if date_from > date_to:
        raise HTTPException(status_code=400, detail="The start date is after the end date")
    where = "WHERE d.deducted_on BETWEEN $1 AND $2 AND ($3::uuid IS NULL OR d.branch_id = $3)"
    limit = "" if format != "json" else f" LIMIT {_PAGE} OFFSET {(page - 1) * _PAGE}"
    async with ctx.transaction() as conn:
        given = (date_from, date_to, await branch.limited_to(conn))
        rows = await conn.fetch(f"{_SELECT} {where} ORDER BY d.deducted_on, d.created_at, d.id{limit}", *given)
        sums = await conn.fetchrow(
            f"""
            SELECT count(*) AS total, COALESCE(SUM(d.total_value) FILTER (WHERE NOT d.cancelled), 0) AS total_value,
                   COALESCE(SUM(d.total_vat) FILTER (WHERE NOT d.cancelled), 0) AS total_vat,
                   COALESCE(SUM(d.total_deducted) FILTER (WHERE NOT d.cancelled), 0) AS total_deducted,
                   count(*) FILTER (WHERE NOT d.cancelled AND d.certificate_no IS NULL) AS waiting
            FROM ({_SELECT} {where}) d
            """,
            *given,
        )
    items = [_out(row) for row in rows]
    totals = VatDeductionTotals(**{name: sums[name] for name in VatDeductionTotals.model_fields})
    if format == "json":
        return VatDeductionPage(items=items, total=sums["total"], page=page, page_size=_PAGE, totals=totals)
    lines = [[
        item.deducted_on, item.certificate_no or "", item.issued_on,
        (item.supplier_name_bn if lang == "bn" else None) or item.supplier_name_en, item.supplier_bin,
        ", ".join(line.invoice_no for line in item.lines), item.total_value, item.total_vat, item.total_deducted,
        "Cancelled" if item.cancelled else "",
    ] for item in items]
    lines.append(["Total", None, None, None, None, None, totals.total_value, totals.total_vat, totals.total_deducted, None])
    return await report_file(
        ctx, auth, format, lang, title="VAT deducted at source", name=f"vat_deducted_{date_from}_to_{date_to}",
        headers=["Date", "Certificate", "Issued", "Supplier", "BIN", "Invoices", "Value with VAT", "VAT",
                 "VAT deducted", "Status"],
        rows=lines, period=(date_from, date_to),
    )


@router.post("/{deduction_id}/certificate", response_model=VatDeductionOut)
async def issue_certificate(
    ctx: TenantCtxDep, deduction_id: UUID, body: CertificateIssue, auth: AccountantDep, branch: BranchDep
):
    """Number the Mushak 6.6, once the VAT is in the treasury. A second call gives the same one."""
    async with ctx.transaction() as conn:
        await conn.fetchval("SELECT id FROM tenant_data.vat_deductions WHERE id = $1 FOR UPDATE", deduction_id)
        deduction = await _read(conn, deduction_id, branch)
        if deduction.certificate_no:
            return deduction
        if deduction.cancelled:
            raise HTTPException(status_code=409, detail="This deduction is cancelled")
        if not deduction.deducted_on <= body.deposited_on <= shop_today():
            raise HTTPException(
                status_code=400, detail="The deposit date must be from the day of the deduction until today"
            )
        number = await _next_no(conn, ctx.tenant_id, "certificate", "VDS")
        await conn.execute(
            """
            UPDATE tenant_data.vat_deductions
            SET certificate_no = $2, issued_on = $3, deposit_method = $4, deposit_ref = $5, deposited_on = $6,
                issued_by = $7
            WHERE id = $1
            """,
            deduction_id, number, shop_today(), body.deposit_method, body.deposit_ref, body.deposited_on,
            UUID(str(auth["uid"])),
        )
        return await _read(conn, deduction_id, branch)


@router.get("/{deduction_id}/pdf")
async def certificate_pdf(ctx: TenantCtxDep, deduction_id: UUID, _auth: AccountantDep, branch: BranchDep):
    """The certificate on the government's form, in Bangla."""
    async with ctx.transaction() as conn:
        deduction = await _read(conn, deduction_id, branch)
        if not deduction.certificate_no:
            raise HTTPException(status_code=409, detail="The certificate is not issued yet")
        settings = await conn.fetchrow("SELECT * FROM platform.tenant_settings WHERE tenant_id = $1", ctx.tenant_id)
        at = await conn.fetchrow("SELECT * FROM tenant_data.branches WHERE id = $1", deduction.branch_id)
    content = await run_in_threadpool(mushak66_pdf, deduction, at_branch(settings, at), ctx.subdomain or "")
    return Response(
        content=content, media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{deduction.certificate_no}.pdf"'},
    )
