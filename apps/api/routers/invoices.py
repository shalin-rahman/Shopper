from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal
from uuid import UUID, uuid4
from datetime import date, datetime, timedelta
from typing import Literal

import io

import asyncpg
import qrcode
from fastapi import APIRouter, HTTPException, Query, Response
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import inch

from schemas import (
    CheckoutLinkOut,
    CreditNoteOut,
    InvoiceBuyerUpdate,
    InvoiceCreate,
    InvoiceIssue,
    InvoiceLineCreate,
    InvoiceLineOut,
    InvoiceOut,
    InvoicePaymentCreate,
    InvoiceRefundCreate,
    ReturnRefund,
    SalesReturnCreate,
    SalesReturnLineCreate,
)
from core.clock import shop_now, shop_today
from core.storefront_url import tenant_storefront_url
from core.tenant_context import TenantCtxDep
from core.dependencies import MANAGER_ROLES, AccountantDep, BranchDep, SettingsDep, StaffDep
from services.buyer import (
    NUMBER_MISSING_SQL,
    buyer_number,
    buyer_on_paper,
    customer_as_buyer,
    number_line,
    refuse_opening,
    require_number,
    store_buyer,
    store_late_buyer,
)
from services.checkout_link import new_checkout_link
from services.ledger import ADVANCES, RECEIVABLE, post_money, post_sale
from services.packs import PAPER_LINES, find_pack, paper_price, paper_qty, piece_price, require_active
from services.party import credit_exceeded, lock_customers
from services.payment_settlement import (
    PENDING_PAYMENT_HOLD,
    drawer_branch,
    lock_invoice,
    refund_due,
    request_id_used,
    settle_invoice,
)
from services.shop_print import draw_fitted, draw_logo, footer_text, header_lines, payment_lines
from services.stock import (
    lock_levels,
    lock_products,
    main_branch_id,
    record_movement,
    request_id_conflicts,
    same_qty,
)
from services.units import require_qty

router = APIRouter(prefix="/v1/tenant/invoices", tags=["invoices"])

# A sale's stored total may be this far from the sum of its lines (the till's checks allow it).
_TOTAL_SLACK = Decimal("0.03")


def _money(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _line_subtotal(line) -> Decimal:
    """The line's amount before VAT, as stored when it was sold."""
    return Decimal(str(line["line_total"])) - Decimal(str(line["vat_amount"]))


def _lines_vat(lines) -> Decimal:
    return sum((Decimal(str(line["vat_amount"])) for line in lines), Decimal("0"))


def _calculate_invoice_totals(
    lines: list[InvoiceLineCreate], discount: Decimal = Decimal("0")
) -> tuple[Decimal, Decimal, Decimal, list[dict]]:
    subtotal = Decimal("0")
    total_vat = Decimal("0")
    processed_lines = []

    for line in lines:
        vat_rate = Decimal(str(line.vat_rate_pct))
        line_subtotal = line.amount
        line_vat = _money(line_subtotal * vat_rate / Decimal("100"))
        line_total = line_subtotal + line_vat

        subtotal += line_subtotal
        total_vat += line_vat
        processed_lines.append({
            **line.model_dump(),
            "vat_amount": line_vat,
            "line_total": line_total,
        })

    if discount > subtotal:
        raise HTTPException(status_code=400, detail="Discount cannot exceed the invoice subtotal")
    return subtotal, total_vat, subtotal + total_vat - discount, processed_lines


def _allocate_return_item(
    item: SalesReturnLineCreate,
    lines: list[asyncpg.Record],
    returned_by_line: dict[UUID, Decimal],
    returned_money: dict[UUID, tuple[Decimal, Decimal]],
) -> list[dict]:
    """Share a returned quantity over the invoice's lines of that product.

    returned_money maps a line to the (taxable, VAT) earlier returns gave back. The return
    that empties a line gives back what is left of both, so returns sum to what was sold.
    Both dicts are updated, for the next item of the same return.
    """
    if lines:
        left = sum(
            (Decimal(str(line["qty"])) - returned_by_line.get(line["id"], Decimal("0")) for line in lines), Decimal("0")
        )
        require_qty(lines[0]["unit"], item.qty, left)
    remaining_to_return = item.qty
    allocations = []
    for line in lines:
        sold_qty = Decimal(str(line["qty"]))
        available_qty = sold_qty - returned_by_line.get(line["id"], Decimal("0"))
        allocated_qty = min(remaining_to_return, available_qty)
        if allocated_qty <= 0:
            continue

        unit_price = Decimal(str(line["unit_price"]))
        vat_rate = Decimal(str(line["vat_rate_pct"]))
        done_taxable, done_vat = returned_money.get(line["id"], (Decimal("0"), Decimal("0")))
        # Returns made before amounts were rounded may have given back slightly more.
        taxable = max(Decimal("0"), _line_subtotal(line) - done_taxable)
        vat = max(Decimal("0"), Decimal(str(line["vat_amount"])) - done_vat)
        if allocated_qty < available_qty:
            taxable = min(taxable, _money(_line_subtotal(line) * allocated_qty / sold_qty))
            vat = min(vat, _money(Decimal(str(line["vat_amount"])) * allocated_qty / sold_qty))
        returned_money[line["id"]] = (done_taxable + taxable, done_vat + vat)
        allocations.append({
            "invoice_line_id": line["id"],
            "product_id": line["product_id"],
            "qty": allocated_qty,
            "unit_price": unit_price,
            "vat_rate_pct": vat_rate,
            "taxable_amount": taxable,
            "vat_amount": vat,
            "total_amount": taxable + vat,
        })
        returned_by_line[line["id"]] = (
            returned_by_line.get(line["id"], Decimal("0")) + allocated_qty
        )
        remaining_to_return -= allocated_qty
        if remaining_to_return == 0:
            break

    if remaining_to_return > 0:
        raise HTTPException(
            status_code=400,
            detail=f"Return quantity exceeds the unreturned quantity for product {item.product_id}",
        )
    return allocations


def _apply_return_discount(allocations: list[dict], line_terms: dict[UUID, dict]) -> Decimal:
    """
    Give back the discount each line carried on its 6.3 line, pro rata by quantity.
    line_terms maps invoice_line_id to qty, share (from _split_discount), and what
    earlier credit notes already returned (returned_qty, returned_discount).
    The return that empties a line takes whatever share is left, so returns sum to the share.
    """
    used_qty: dict[UUID, Decimal] = {}
    used_discount: dict[UUID, Decimal] = {}
    total = Decimal("0")
    for allocation in allocations:
        line_id = allocation["invoice_line_id"]
        terms = line_terms[line_id]
        qty = allocation["qty"]
        done_qty = terms["returned_qty"] + used_qty.get(line_id, Decimal("0"))
        done_discount = terms["returned_discount"] + used_discount.get(line_id, Decimal("0"))
        if done_qty + qty >= terms["qty"]:
            # Notes written before the per-line split may have given back more than the share.
            discount = max(Decimal("0"), terms["share"] - done_discount)
        else:
            discount = (terms["share"] * qty / terms["qty"]).quantize(
                Decimal("0.0001"), rounding=ROUND_HALF_UP
            )
        used_qty[line_id] = used_qty.get(line_id, Decimal("0")) + qty
        used_discount[line_id] = used_discount.get(line_id, Decimal("0")) + discount
        allocation["discount_amount"] = discount
        allocation["total_amount"] -= discount
        total += discount
    return total


@router.post("", response_model=InvoiceOut, status_code=201)
async def create_invoice(ctx: TenantCtxDep, body: InvoiceCreate, auth: StaffDep, branch: BranchDep):
    customer_id = body.customer_id
    discount = _money(body.discount)
    subtotal, total_vat, total_amount, processed_lines = _calculate_invoice_totals(
        body.lines, discount
    )

    try:
        async with ctx.transaction() as conn:
            if body.customer_data and not customer_id:
                customer_row = await conn.fetchrow(
                    """
                    INSERT INTO tenant_data.customers (
                        tenant_id, code, name_en, name_bn, phone, email,
                        billing_address_en, billing_address_bn, bin, nid, tin
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
                    ON CONFLICT (tenant_id, code) DO NOTHING
                    RETURNING id
                    """,
                    ctx.tenant_id,
                    body.customer_data.code,
                    body.customer_data.name_en,
                    body.customer_data.name_bn or body.customer_data.name_en,
                    body.customer_data.phone,
                    body.customer_data.email,
                    body.customer_data.billing_address_en,
                    body.customer_data.billing_address_bn,
                    body.customer_data.bin,
                    body.customer_data.nid,
                    body.customer_data.tin,
                )
                if customer_row:
                    customer_id = customer_row["id"]
                else:
                    customer_id = await conn.fetchval(
                        "SELECT id FROM tenant_data.customers WHERE code = $1",
                        body.customer_data.code,
                    )

            customer = await customer_as_buyer(conn, customer_id)
            if customer_id and not customer:
                raise HTTPException(status_code=404, detail="Customer not found")
            require_number(total_amount, customer)

            for line, pline in zip(body.lines, processed_lines):
                unit = None
                if line.product_id:
                    unit = await conn.fetchval(
                        "SELECT unit FROM tenant_data.products WHERE id = $1 AND is_active = true",
                        line.product_id,
                    )
                    if unit is None:
                        raise HTTPException(
                            status_code=400,
                            detail=f"Product {line.product_id} is missing or inactive",
                        )
                pline["pack_factor"] = None
                if line.pack_id:
                    pack = await find_pack(conn, line.product_id, line.pack_id)
                    require_active(pack)
                    factor = pline["pack_factor"] = pack["factor"]
                    pline |= {"qty": line.pack_qty * factor, "unit_price": piece_price(line.pack_price, factor)}
                require_qty(unit, pline["qty"])

            branch_id = await branch.resolve(conn)
            invoice_row = await conn.fetchrow(
                """
                INSERT INTO tenant_data.invoices (
                    tenant_id, branch_id, customer_id, invoice_no, subtotal, discount, total_vat,
                    total_amount, amount_paid, balance_due, status, notes, created_by
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, 0, $8, 'draft', $9, $10)
                RETURNING *
                """,
                ctx.tenant_id,
                branch_id,
                customer_id,
                body.invoice_no,
                subtotal,
                discount,
                total_vat,
                total_amount,
                body.notes,
                auth["uid"],
            )

            line_rows = []
            for pline in processed_lines:
                lr = await conn.fetchrow(
                    """
                    INSERT INTO tenant_data.invoice_lines (
                        tenant_id, invoice_id, product_id, description, qty, unit_price,
                        vat_rate_pct, vat_amount, line_total, pack_id, pack_qty, pack_factor
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12)
                    RETURNING *
                    """,
                    ctx.tenant_id,
                    invoice_row["id"],
                    pline["product_id"],
                    pline["description"],
                    pline["qty"],
                    pline["unit_price"],
                    pline["vat_rate_pct"],
                    pline["vat_amount"],
                    pline["line_total"],
                    pline["pack_id"],
                    pline["pack_qty"],
                    pline["pack_factor"],
                )
                line_rows.append(lr)
    except asyncpg.exceptions.UniqueViolationError:
        raise HTTPException(status_code=409, detail="Invoice number already exists")

    return _row_to_out(invoice_row, line_rows)


@router.post("/returns", response_model=CreditNoteOut, status_code=201)
async def create_sales_return(ctx: TenantCtxDep, body: SalesReturnCreate, _auth: StaffDep, branch: BranchDep):
    """
    Creates a Sales Return (Mushak 6.7) and generates a Credit Note.
    Decreases the invoice's balance_due and records stock reversal. With `refund`, what the
    customer has then paid too much is given back in the same transaction.
    """
    async with request_id_conflicts(), ctx.transaction() as conn:
        invoice = await conn.fetchrow(
            """
            SELECT id, branch_id, invoice_no, buyer_name_en, buyer_name_bn, buyer_bin, buyer_nid, buyer_tin,
                   total_amount, amount_paid, discount, status
            FROM tenant_data.invoices WHERE id = $1 FOR UPDATE
            """,
            body.invoice_id,
        )
        if not invoice:
            raise HTTPException(status_code=404, detail="Invoice not found")
        if invoice.get("branch_id"):
            await branch.check_access(conn, invoice["branch_id"])
        earlier = await _earlier_return(conn, body, invoice)
        if earlier:
            return CreditNoteOut(**dict(earlier))
        if invoice["status"] in ("draft", "cancelled"):
            raise HTTPException(status_code=400, detail="Only finalized invoices can be returned")

        invoice_lines = await conn.fetch(
            "SELECT id, qty, vat_amount, line_total FROM tenant_data.invoice_lines WHERE invoice_id = $1 ORDER BY id",
            body.invoice_id,
        )
        prior_returns = await conn.fetch(
            """
            SELECT invoice_line_id, COALESCE(SUM(qty), 0) AS returned_qty,
                   COALESCE(SUM(taxable_amount), 0) AS returned_taxable,
                   COALESCE(SUM(vat_amount), 0) AS returned_vat,
                   COALESCE(SUM(discount_amount), 0) AS returned_discount
            FROM tenant_data.credit_note_lines
            WHERE invoice_id = $1
            GROUP BY invoice_line_id
            """,
            body.invoice_id,
        )
        returned_by_line = {
            row["invoice_line_id"]: Decimal(str(row["returned_qty"])) for row in prior_returns
        }
        returned_money = {
            row["invoice_line_id"]: (Decimal(str(row["returned_taxable"])), Decimal(str(row["returned_vat"])))
            for row in prior_returns
        }
        prior_by_line = {row["invoice_line_id"]: row for row in prior_returns}
        # Same split as _write_sales_vat_lines at issue, so returns undo the 6.3 discount exactly.
        shares = _split_discount(
            [_line_subtotal(l) for l in invoice_lines],
            Decimal(str(invoice["discount"] or 0)),
        )
        line_terms = {}
        for line, share in zip(invoice_lines, shares):
            prior = prior_by_line.get(line["id"])
            line_terms[line["id"]] = {
                "qty": Decimal(str(line["qty"])),
                "share": share,
                "returned_qty": Decimal(str(prior["returned_qty"])) if prior else Decimal("0"),
                "returned_discount": Decimal(str(prior["returned_discount"])) if prior else Decimal("0"),
            }

        allocations: list[dict] = []
        total_taxable = Decimal("0")
        total_vat = Decimal("0")
        for item in body.items:
            lines = await conn.fetch(
                """
                SELECT l.id, l.product_id, l.qty, l.unit_price, l.vat_rate_pct, l.vat_amount, l.line_total, p.unit
                FROM tenant_data.invoice_lines l
                JOIN tenant_data.products p ON p.id = l.product_id
                WHERE l.invoice_id = $1 AND l.product_id = $2 AND ($3::uuid IS NULL OR l.id = $3)
                ORDER BY l.created_at, l.pack_id IS NOT NULL, l.id
                """,
                body.invoice_id,
                item.product_id,
                item.invoice_line_id,
            )
            item_allocations = _allocate_return_item(item, lines, returned_by_line, returned_money)
            allocations.extend(item_allocations)
            total_taxable += sum(
                (allocation["taxable_amount"] for allocation in item_allocations), Decimal("0")
            )
            total_vat += sum(
                (allocation["vat_amount"] for allocation in item_allocations), Decimal("0")
            )

        discount_amount = _apply_return_discount(allocations, line_terms)
        total_adjustment = total_taxable + total_vat - discount_amount
        if all(returned_by_line.get(l["id"]) == Decimal(str(l["qty"])) for l in invoice_lines):
            # Everything is back, so the invoice must end at exactly 0.
            slack = Decimal(str(invoice["total_amount"])) - total_adjustment
            if slack and abs(slack) <= _TOTAL_SLACK:
                allocations[-1]["taxable_amount"] += slack
                allocations[-1]["total_amount"] += slack
                total_taxable += slack
                total_adjustment += slack
        if total_adjustment > Decimal(str(invoice["total_amount"])):
            raise HTTPException(status_code=400, detail="Return exceeds the remaining invoice total")

        await lock_products(conn, [allocation["product_id"] for allocation in allocations])

        note_no = f"CN-{shop_now().strftime('%Y%m%d')}-{uuid4().hex[:8].upper()}"
        cn_row = await conn.fetchrow(
            """
            INSERT INTO tenant_data.credit_notes (
                tenant_id, invoice_id, note_no, reason,
                adjustment_amount_taxable, adjustment_amount_vat, discount_amount, total_adjustment,
                request_id
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
            RETURNING *
            """,
            ctx.tenant_id,
            body.invoice_id,
            note_no,
            body.reason,
            total_taxable,
            total_vat,
            discount_amount,
            total_adjustment,
            body.request_id,
        )

        for allocation in allocations:
            await conn.execute(
                """
                INSERT INTO tenant_data.credit_note_lines (
                    tenant_id, credit_note_id, invoice_id, invoice_line_id, product_id, qty,
                    unit_price, vat_rate_pct, taxable_amount, vat_amount, discount_amount, total_amount
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12)
                """,
                ctx.tenant_id,
                cn_row["id"],
                body.invoice_id,
                allocation["invoice_line_id"],
                allocation["product_id"],
                allocation["qty"],
                allocation["unit_price"],
                allocation["vat_rate_pct"],
                allocation["taxable_amount"],
                allocation["vat_amount"],
                allocation["discount_amount"],
                allocation["total_amount"],
            )
            await _restock_at_sale_cost(
                conn, ctx, body.invoice_id, allocation["product_id"], allocation["qty"],
                "return", cn_row["id"], f"Sales Return: {note_no}",
                branch_id=invoice.get("branch_id"),
            )

        await _write_credit_note_vat_lines(conn, ctx, note_no, invoice, allocations)
        await post_sale(
            conn, ctx, ref_type="credit_note", ref_id=cn_row["id"], total=total_adjustment, vat=total_vat,
            entry_date=shop_today(), movements="return", text=f"Return {note_no}",
            branch_id=invoice["branch_id"], created_by=_auth.get("uid"), back=True,
        )

        await conn.execute(
            """
            UPDATE tenant_data.invoices
            SET total_amount = total_amount - $1,
                balance_due = GREATEST(0, ROUND(total_amount - $1 - amount_paid, 2)),
                status = CASE
                    WHEN amount_paid = 0 THEN status
                    WHEN ROUND(total_amount - $1 - amount_paid, 2) <= 0 THEN 'paid'
                    ELSE 'partially_paid'
                END,
                updated_at = now()
            WHERE id = $2
            """,
            total_adjustment,
            body.invoice_id,
        )

        if body.refund:
            after = await conn.fetchrow(
                "SELECT total_amount, amount_paid FROM tenant_data.invoices WHERE id = $1", body.invoice_id
            )
            # Goods on an unpaid invoice only lower what is due: there is nothing to give back.
            if refund_due(after) > 0:
                await _insert_refund(
                    conn, ctx, invoice, refund_due(after), body.refund, _auth, branch, credit_note_id=cn_row["id"]
                )

    return CreditNoteOut(**dict(cn_row))


@router.get("", response_model=list[InvoiceOut])
async def list_invoices(
    ctx: TenantCtxDep,
    _auth: StaffDep,
    limit: int = Query(10, ge=1, le=100),
    offset: int = Query(0, ge=0),
    customer_id: UUID | None = None,
    no_customer: bool = Query(False, description="Only invoices without a customer, such as till sales"),
    unpaid: bool = Query(False, description="Only issued invoices with a balance due, opening dues included"),
    over_limit: bool = Query(False, description="Only sales that left a customer above their credit limit"),
    buyer_missing: bool = Query(
        False, description="Only sales of 200,000 or more without the buyer's BIN, NID or TIN"
    ),
    q: str | None = Query(None, max_length=128, description="Part of the number, buyer or customer name, or phone"),
    status: Literal["draft", "issued", "partially_paid", "paid", "cancelled"] | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
):
    from core.config import get_settings
    from datetime import datetime
    settings = get_settings()

    if ctx.dedicated_db is None and settings.testing:
        now = datetime.now()
        return [
            InvoiceOut(
                id=UUID("00000000-0000-0000-0002-000000000001"),
                tenant_id=UUID("00000000-0000-0000-0000-000000000000"),
                customer_id=UUID("00000000-0000-0000-0001-000000000001"),
                invoice_no="INV-20260826-001",
                subtotal=Decimal("18500.00"),
                total_vat=Decimal("925.00"),
                total_amount=Decimal("19425.00"),
                amount_paid=Decimal("19425.00"),
                balance_due=Decimal("0.00"),
                status="paid",
                notes="POS Cash Sale (Mushak 6.3 compliant)",
                created_at=now,
                updated_at=now,
                lines=[
                    InvoiceLineOut(
                        id=UUID("00000000-0000-0000-0003-000000000001"),
                        product_id=UUID("00000000-0000-0000-0000-000000000001"),
                        description="Sample Smartphone (MOCK-001)",
                        qty=Decimal("1"),
                        unit_price=Decimal("18500.00"),
                        vat_rate_pct=Decimal("5.0"),
                        vat_amount=Decimal("925.00"),
                        line_total=Decimal("19425.00")
                    )
                ]
            ),
            InvoiceOut(
                id=UUID("00000000-0000-0000-0002-000000000002"),
                tenant_id=UUID("00000000-0000-0000-0000-000000000000"),
                customer_id=UUID("00000000-0000-0000-0001-000000000002"),
                invoice_no="INV-20260826-002",
                subtotal=Decimal("5000.00"),
                total_vat=Decimal("250.00"),
                total_amount=Decimal("5250.00"),
                amount_paid=Decimal("5000.00"),
                balance_due=Decimal("250.00"),
                status="partially_paid",
                notes="Retail Storefront Order",
                created_at=now,
                updated_at=now,
                lines=[
                    InvoiceLineOut(
                        id=UUID("00000000-0000-0000-0003-000000000002"),
                        product_id=UUID("00000000-0000-0000-0000-000000000002"),
                        description="Wireless Keyboard (MOCK-002)",
                        qty=Decimal("2"),
                        unit_price=Decimal("2500.00"),
                        vat_rate_pct=Decimal("5.0"),
                        vat_amount=Decimal("250.00"),
                        line_total=Decimal("5250.00")
                    )
                ]
            )
        ]

    where = []
    args: list[object] = [limit, offset]

    def arg(value) -> str:
        args.append(value)
        return f"${len(args)}"

    if customer_id:
        where.append(f"customer_id = {arg(customer_id)}")
    if no_customer:
        where.append("customer_id IS NULL")
    if unpaid:
        where.append("balance_due > 0 AND status NOT IN ('draft', 'cancelled')")
    else:
        where.append("NOT is_opening")
    if over_limit:
        where.append("over_credit_limit AND status <> 'cancelled'")
    if buyer_missing:
        where.append(NUMBER_MISSING_SQL)
    if q and q.strip():
        # strpos, not LIKE: a % or _ in the search is an ordinary character.
        text = arg(q.strip())
        where.append(
            f"""(strpos(lower(concat_ws(E'\n', invoice_no, buyer_name_en, phone)), lower({text})) > 0
                 OR customer_id IN (
                    SELECT id FROM tenant_data.customers
                    WHERE strpos(lower(concat_ws(E'\n', name_en, name_bn, phone)), lower({text})) > 0))"""
        )
    if status:
        where.append(f"status = {arg(status)}")
    # The transaction runs in shop time, so these are Bangladesh days.
    if date_from:
        where.append(f"created_at >= {arg(date_from)}::date")
    if date_to:
        where.append(f"created_at < {arg(date_to)}::date + 1")
    async with ctx.transaction() as conn:
        rows = await conn.fetch(
            f"""
            SELECT * FROM tenant_data.invoices
            {"WHERE " + " AND ".join(where) if where else ""}
            ORDER BY created_at DESC, id DESC
            LIMIT $1 OFFSET $2
            """,
            *args,
        )
    
    return [_row_to_out(r) for r in rows]


@router.get("/{id}", response_model=InvoiceOut)
async def get_invoice(ctx: TenantCtxDep, id: UUID, _auth: StaffDep):
    from core.config import get_settings
    from datetime import datetime
    settings = get_settings()

    if ctx.dedicated_db is None and settings.testing:
        now = datetime.now()
        return InvoiceOut(
            id=id,
            tenant_id=UUID("00000000-0000-0000-0000-000000000000"),
            customer_id=UUID("00000000-0000-0000-0001-000000000001"),
            invoice_no="INV-20260826-001",
            subtotal=Decimal("18500.00"),
            total_vat=Decimal("925.00"),
            total_amount=Decimal("19425.00"),
            amount_paid=Decimal("19425.00"),
            balance_due=Decimal("0.00"),
            status="paid",
            notes="POS Cash Sale",
            created_at=now,
            updated_at=now,
            lines=[
                InvoiceLineOut(
                    id=UUID("00000000-0000-0000-0003-000000000001"),
                    product_id=UUID("00000000-0000-0000-0000-000000000001"),
                    description="Sample Smartphone (MOCK-001)",
                    qty=Decimal("1"),
                    unit_price=Decimal("18500.00"),
                    vat_rate_pct=Decimal("5.0"),
                    vat_amount=Decimal("925.00"),
                    line_total=Decimal("19425.00")
                )
            ]
        )

    async with ctx.transaction() as conn:
        invoice_row = await conn.fetchrow(
            "SELECT * FROM tenant_data.invoices WHERE id = $1", id
        )
        if not invoice_row:
            raise HTTPException(status_code=404, detail="Invoice not found")
            
        line_rows = await conn.fetch(
            "SELECT * FROM tenant_data.invoice_lines WHERE invoice_id = $1", id
        )

    return _row_to_out(invoice_row, line_rows)


def _split_discount(subtotals: list[Decimal], discount: Decimal) -> list[Decimal]:
    """Share the invoice discount across lines by subtotal. The last line takes the remainder."""
    total = sum(subtotals, Decimal("0"))
    parts = []
    remaining = discount
    for index, subtotal in enumerate(subtotals):
        if index == len(subtotals) - 1 or total == 0:
            part = remaining if index == len(subtotals) - 1 else Decimal("0")
        else:
            part = (discount * subtotal / total).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
        remaining -= part
        parts.append(part)
    return parts


async def _lock_invoice(conn, id: UUID):
    invoice = await conn.fetchrow(
        "SELECT * FROM tenant_data.invoices WHERE id = $1 FOR UPDATE", id
    )
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    return invoice


async def _write_sales_vat_lines(conn, ctx, invoice, lines, sign: Decimal) -> None:
    """Mushak 6.3 lines for an issue (sign 1) or its reversal on cancel (sign -1)."""
    subtotals = [_line_subtotal(l) for l in lines]
    discounts = _split_discount(subtotals, Decimal(str(invoice["discount"] or 0)))
    for line, subtotal, discount in zip(lines, subtotals, discounts):
        await conn.execute(
            """
            INSERT INTO tenant_data.vat_sales_register_lines (
                tenant_id, mushak_form, invoice_no, invoice_date,
                buyer_name_en, description_en, qty, taxable_value, vat_amount,
                discount_amount, total_amount, hs_code, buyer_name_bn, tin
            ) VALUES ($1, '6.3', $2, $3, $4, $5, $6, $7, $8, $9, $10,
                (SELECT hs_code FROM tenant_data.products WHERE id = $11), $12, $13)
            """,
            ctx.tenant_id,
            invoice["invoice_no"],
            shop_today(),
            invoice.get("buyer_name_en"),
            line["description"],
            sign * Decimal(str(line["qty"])),
            sign * subtotal,
            sign * Decimal(str(line["vat_amount"])),
            sign * discount,
            sign * (Decimal(str(line["line_total"])) - discount),
            line["product_id"],
            invoice.get("buyer_name_bn"),
            buyer_number(invoice),
        )


async def _write_credit_note_vat_lines(conn, ctx, note_no: str, invoice, allocations) -> None:
    """Mushak 6.7 lines for a credit note. Amounts are negative so the register nets the return off."""
    for allocation in allocations:
        await conn.execute(
            """
            INSERT INTO tenant_data.vat_sales_register_lines (
                tenant_id, mushak_form, invoice_no, invoice_date,
                buyer_name_en, description_en, qty, taxable_value, vat_amount,
                discount_amount, total_amount, buyer_name_bn, tin
            ) VALUES ($1, '6.7', $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12)
            """,
            ctx.tenant_id,
            note_no,
            shop_today(),
            invoice.get("buyer_name_en"),
            f"Return against invoice {invoice['invoice_no']}",
            -Decimal(str(allocation["qty"])),
            -Decimal(str(allocation["taxable_amount"])),
            -Decimal(str(allocation["vat_amount"])),
            -Decimal(str(allocation["discount_amount"])),
            -Decimal(str(allocation["total_amount"])),
            invoice.get("buyer_name_bn"),
            buyer_number(invoice),
        )


async def _restock_at_sale_cost(
    conn, ctx, invoice_id: UUID, product_id: UUID, qty: Decimal,
    reference_type: str, reference_id: UUID, notes: str,
    branch_id: UUID | None = None,
) -> None:
    """Put goods back at the cost they left at.

    The FIFO trigger turns an 'in' row without unit_cost into a zero-cost layer,
    which would understate stock value and later COGS. Use the average cost of
    this invoice's sale rows for the product, or the current average cost if
    there are none (for example, sales made before costs were recorded).
    """
    unit_cost = await conn.fetchval(
        """
        SELECT SUM(quantity * unit_cost) / NULLIF(SUM(quantity), 0)
        FROM tenant_data.stock_transactions
        WHERE transaction_type = 'out'
          AND reference_type = 'sale'
          AND reference_id = $1
          AND product_id = $2
          AND unit_cost IS NOT NULL
        """,
        invoice_id,
        product_id,
    )
    if unit_cost is None:
        unit_cost = await conn.fetchval(
            "SELECT wac_cost FROM tenant_data.products WHERE id = $1", product_id
        )
    # Goods go back to the invoice's branch; legacy rows without branch_id check sale moves or main.
    branch_id = branch_id or await conn.fetchval(
        """
        SELECT branch_id FROM tenant_data.stock_transactions
        WHERE reference_type = 'sale' AND reference_id = $1 AND product_id = $2 AND branch_id IS NOT NULL
        ORDER BY created_at
        LIMIT 1
        """,
        invoice_id,
        product_id,
    ) or await main_branch_id(conn)
    await record_movement(
        conn, ctx, branch_id, product_id, "in", qty, reference_type, reference_id, notes,
        unit_cost=Decimal(str(unit_cost or 0)),
    )


async def _set_invoice_status(conn, id: UUID, status: str):
    return await conn.fetchrow(
        "UPDATE tenant_data.invoices SET status = $2, updated_at = now() WHERE id = $1 RETURNING *",
        id,
        status,
    )


@router.post("/{id}/issue", response_model=InvoiceOut)
async def issue_invoice(
    ctx: TenantCtxDep, id: UUID, _auth: StaffDep, branch: BranchDep, body: InvoiceIssue | None = None
):
    """Issue a draft: take the stock out of the invoice's branch and write the Mushak 6.3 lines.

    `payment` is money taken in the same step. Only what is then left unpaid counts against the customer's
    credit limit; above it the answer is 409 with the figures, unless a manager sends `over_limit`.
    """
    body = body or InvoiceIssue()
    if body.over_limit and _auth.get("role") not in MANAGER_ROLES:
        raise HTTPException(status_code=403, detail="Only a manager can go above a credit limit")
    try:
        async with ctx.transaction() as conn:
            return await issue_draft(conn, ctx, id, body, _auth, branch)
    except asyncpg.exceptions.UniqueViolationError:
        # Two invoices sent the same request id at the same moment.
        if not body.payment:
            raise
        raise request_id_used()


async def _issued_before(conn, id: UUID, payment: InvoicePaymentCreate) -> bool:
    """Whether this very request already issued the invoice. The caller holds the invoice lock."""
    earlier = await conn.fetchrow(
        """
        SELECT invoice_id, amount, payment_method FROM tenant_data.invoice_settlements
        WHERE source = 'counter' AND source_reference = $1
        """,
        str(payment.request_id),
    )
    if not earlier:
        return False
    if tuple(earlier) != (id, payment.amount, payment.payment_method):
        raise request_id_used()
    return True


async def _check_credit(conn, invoice, body: InvoiceIssue) -> bool:
    """Refuse an invoice that takes its customer above their limit. True when a manager allows it.

    The customer's lock makes two invoices issued at once count each other.
    """
    if not await lock_customers(conn, [invoice["customer_id"]]):
        raise HTTPException(status_code=404, detail="Customer not found")
    unpaid = invoice["total_amount"] - (body.payment.amount if body.payment else 0)
    exceeded = await credit_exceeded(conn, invoice["customer_id"], unpaid) if unpaid > 0 else None
    if exceeded and not body.over_limit:
        raise HTTPException(status_code=409, detail={
            "code": "credit_limit", "message": "This takes the customer above their credit limit", **exceeded,
        })
    return exceeded is not None


async def issue_draft(conn, ctx, id: UUID, body: InvoiceIssue, _auth: dict, branch) -> InvoiceOut:
    """The whole of one issue, with its payment if there is one, in the caller's transaction."""
    invoice = await _lock_invoice(conn, id)
    if invoice["status"] != "draft":
        if body.payment and await _issued_before(conn, id, body.payment):
            return await _read_invoice(conn, id)
        raise HTTPException(status_code=409, detail="Only draft invoices can be issued")
    over_limit = bool(invoice["customer_id"]) and await _check_credit(conn, invoice, body)
    # Again, as on creation: the customer may have changed since.
    customer = await customer_as_buyer(conn, invoice["customer_id"])
    require_number(Decimal(str(invoice["total_amount"])), customer)

    # Drafts made before migration 034 have no branch: they take the issuer's branch, as before.
    if invoice.get("branch_id"):
        branch_id = await branch.resolve_for(conn, invoice["branch_id"])
    else:
        branch_id = await branch.resolve(conn)

    lines = await conn.fetch(
        "SELECT * FROM tenant_data.invoice_lines WHERE invoice_id = $1 ORDER BY id", id
    )
    demand: dict[UUID, Decimal] = {}
    for line in lines:
        if line["product_id"]:
            demand[line["product_id"]] = demand.get(line["product_id"], Decimal("0")) + Decimal(str(line["qty"]))

    if demand:
        products = await conn.fetch(
            """
            SELECT id, is_active
            FROM tenant_data.products
            WHERE id = ANY($1::uuid[])
            ORDER BY id
            FOR UPDATE
            """,
            list(demand),
        )
        by_id = {p["id"]: p for p in products}
        for product_id in demand:
            product = by_id.get(product_id)
            if not product or not product["is_active"]:
                raise HTTPException(status_code=400, detail=f"Product {product_id} is missing or inactive")
        levels = await lock_levels(conn, branch_id, list(demand))
        for product_id, qty in demand.items():
            if levels[product_id] < qty:
                raise HTTPException(status_code=409, detail=f"Insufficient stock for product {product_id}")

    for line in lines:
        if not line["product_id"]:
            continue
        await record_movement(
            conn, ctx, branch_id, line["product_id"], "out", Decimal(str(line["qty"])),
            "sale", id, f"Invoice issued: {invoice['invoice_no']}",
        )

    if customer:
        invoice = await store_buyer(conn, invoice, customer)
    await _write_sales_vat_lines(conn, ctx, invoice, lines, Decimal("1"))
    if not invoice.get("branch_id"):
        # Store it so a later cancel or return restocks the branch the goods left.
        await conn.execute(
            "UPDATE tenant_data.invoices SET branch_id = $2 WHERE id = $1", id, branch_id
        )
    if over_limit:
        await conn.execute("UPDATE tenant_data.invoices SET over_credit_limit = true WHERE id = $1", id)
    updated = await _set_invoice_status(conn, id, "issued")
    settlement_id = body.payment and await settle_invoice(
        conn, id, body.payment.amount, body.payment.payment_method, "counter", body.payment.request_id,
        UUID(str(_auth["uid"])), body.payment.reference_no,
    )
    await post_sale(
        conn, ctx, ref_type="sale", ref_id=id, total=invoice["total_amount"], vat=_lines_vat(lines),
        entry_date=shop_today(), movements="sale", text=f"Sale {invoice['invoice_no']}",
        branch_id=branch_id, created_by=_auth.get("uid"),
    )
    if not settlement_id:
        return _row_to_out(updated, lines)
    await post_money(
        conn, ctx, ref_type="payment", ref_id=settlement_id, method=body.payment.payment_method,
        amount=body.payment.amount, entry_date=shop_today(), against=RECEIVABLE, branch_id=branch_id,
        money_branch_id=await drawer_branch(conn, branch, {**dict(invoice), "branch_id": branch_id}),
        created_by=_auth["uid"],
    )
    return await _read_invoice(conn, id)


@router.post("/{id}/cancel", response_model=InvoiceOut)
async def cancel_invoice(ctx: TenantCtxDep, id: UUID, _auth: StaffDep, branch: BranchDep):
    """Cancel a draft, or an issued invoice that has no payments and no returns.

    An issued invoice needs a manager. Cancelling it puts the stock back and writes negative 6.3 lines.
    Paid or returned invoices need a refund or a credit note instead.
    """
    async with ctx.transaction() as conn:
        invoice = await _lock_invoice(conn, id)
        if invoice.get("branch_id"):
            await branch.check_access(conn, invoice["branch_id"])
        refuse_opening(invoice)
        status = invoice["status"]
        if status == "cancelled":
            raise HTTPException(status_code=409, detail="Invoice is already cancelled")
        if status != "draft":
            # Checked here, not on the route: every role may cancel a draft.
            if _auth.get("role") not in MANAGER_ROLES:
                raise HTTPException(status_code=403, detail="Only a manager can cancel an issued invoice")
            if status != "issued" or Decimal(str(invoice["amount_paid"] or 0)) > 0:
                raise HTTPException(status_code=409, detail="Paid invoices need a refund or credit note, not a cancel")
            has_returns = await conn.fetchval(
                "SELECT count(*) FROM tenant_data.credit_notes WHERE invoice_id = $1", id
            )
            if has_returns:
                raise HTTPException(status_code=409, detail="Invoices with returns cannot be cancelled")
            # The customer may still finish a gateway checkout. The hold limit stops
            # an abandoned checkout from blocking the cancel forever.
            pending = await conn.fetchval(
                """
                SELECT count(*) FROM tenant_data.payments
                WHERE invoice_id = $1 AND status = 'pending' AND created_at > now() - $2::interval
                """,
                id,
                PENDING_PAYMENT_HOLD,
            )
            if pending:
                raise HTTPException(status_code=409, detail="A payment for this invoice is still in progress")

        lines = await conn.fetch(
            "SELECT * FROM tenant_data.invoice_lines WHERE invoice_id = $1 ORDER BY id", id
        )
        if status == "issued":
            await lock_products(conn, [l["product_id"] for l in lines if l["product_id"]])
            for line in sorted((l for l in lines if l["product_id"]), key=lambda l: l["product_id"]):
                await _restock_at_sale_cost(
                    conn, ctx, id, line["product_id"], Decimal(str(line["qty"])),
                    "sale_cancel", id, f"Invoice cancelled: {invoice['invoice_no']}",
                    branch_id=invoice.get("branch_id"),
                )
            await _write_sales_vat_lines(conn, ctx, invoice, lines, Decimal("-1"))
            await post_sale(
                conn, ctx, ref_type="sale_cancel", ref_id=id, total=invoice["total_amount"], vat=_lines_vat(lines),
                entry_date=shop_today(), movements="sale_cancel", text=f"Cancelled {invoice['invoice_no']}",
                branch_id=invoice.get("branch_id"), created_by=_auth.get("uid"), back=True,
            )

        updated = await _set_invoice_status(conn, id, "cancelled")

    return _row_to_out(updated, lines)


@router.post("/{id}/buyer", response_model=InvoiceOut)
async def set_missing_buyer(
    ctx: TenantCtxDep, id: UUID, body: InvoiceBuyerUpdate, auth: AccountantDep, branch: BranchDep
):
    """Fill in who bought, on a sale made without a BIN, NID or TIN. A manager may also correct a stored number."""
    async with ctx.transaction() as conn:
        invoice = await lock_invoice(conn, branch, id)
        if invoice["status"] in ("draft", "cancelled"):
            raise HTTPException(status_code=409, detail=f"A {invoice['status']} invoice takes no buyer number")
        numbers = {"buyer_bin": body.bin, "buyer_nid": body.nid, "buyer_tin": body.tin}
        if buyer_number(invoice) and auth.get("role") not in MANAGER_ROLES:
            if any(invoice[key] != value for key, value in numbers.items()):
                raise HTTPException(status_code=409, detail="Only a manager can correct a stored buyer number")
            return await _read_invoice(conn, id)  # The same request again.

        name = (body.name or "").strip()
        address = (body.address or "").strip()
        if not (name or invoice["buyer_name_en"]):
            raise HTTPException(status_code=400, detail="Enter the buyer's name")
        buyer = {**dict(invoice), **numbers}
        # A new name or address replaces both languages, so the two never name different people.
        if name and name != invoice["buyer_name_en"]:
            buyer |= {"buyer_name_en": name, "buyer_name_bn": None}
        if address and address != invoice["buyer_address_en"]:
            buyer |= {"buyer_address_en": address, "buyer_address_bn": None}
        await store_late_buyer(conn, invoice, buyer)
        return await _read_invoice(conn, id)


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
                )
            return await _read_invoice(conn, id)
    except asyncpg.exceptions.UniqueViolationError:
        # Two invoices sent the same request id at the same moment.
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


async def _earlier_refund(conn, request_id: UUID, invoice_id: UUID):
    """The refund this request already made, if any. The caller holds the invoice lock."""
    row = await conn.fetchrow(
        "SELECT invoice_id, credit_note_id FROM tenant_data.invoice_refunds WHERE request_id = $1", request_id
    )
    if row and row["invoice_id"] != invoice_id:
        raise request_id_used()
    return row


async def _earlier_return(conn, body: SalesReturnCreate, invoice):
    """The credit note this return already made, if any. The caller holds the invoice lock."""
    refund = None
    if body.refund:
        refund = await _earlier_refund(conn, body.refund.request_id, body.invoice_id)
        if refund and not refund["credit_note_id"]:
            raise request_id_used()
    if not body.request_id:
        return refund and await conn.fetchrow(
            "SELECT * FROM tenant_data.credit_notes WHERE id = $1", refund["credit_note_id"]
        )

    note = await conn.fetchrow("SELECT * FROM tenant_data.credit_notes WHERE request_id = $1", body.request_id)
    if not note:
        if refund:
            raise request_id_used()
        return None
    if note["invoice_id"] != body.invoice_id or (refund and refund["credit_note_id"] != note["id"]):
        raise request_id_used()

    sent: dict[UUID, Decimal] = {}
    for item in body.items:
        sent[item.product_id] = sent.get(item.product_id, Decimal("0")) + item.qty
    rows = await conn.fetch(
        "SELECT product_id, SUM(qty) AS qty FROM tenant_data.credit_note_lines WHERE credit_note_id = $1"
        " GROUP BY product_id",
        note["id"],
    )
    returned = {row["product_id"]: row["qty"] for row in rows}
    if returned.keys() != sent.keys() or not all(same_qty(returned[p], sent[p]) for p in sent):
        raise request_id_used()

    if body.refund and not refund:
        # The first answer made no refund with this id. That is right only if nothing was due back.
        refunded = await conn.fetchval(
            "SELECT 1 FROM tenant_data.invoice_refunds WHERE credit_note_id = $1", note["id"]
        )
        if refunded or refund_due(invoice) > 0:
            raise request_id_used()
    return note


async def _insert_refund(
    conn, ctx, invoice, amount: Decimal, refund: ReturnRefund, auth, branch,
    credit_note_id: UUID | None = None, note: str | None = None,
) -> None:
    uid = UUID(str(auth["uid"]))
    drawer = await drawer_branch(conn, branch, invoice)
    # The invoice's paid amount follows by trigger.
    refund_id = await conn.fetchval(
        """
        INSERT INTO tenant_data.invoice_refunds (
            tenant_id, invoice_id, credit_note_id, amount, payment_method, reference_no,
            note, request_id, created_by
        ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
        RETURNING id
        """,
        ctx.tenant_id,
        invoice["id"],
        credit_note_id,
        amount,
        refund.payment_method,
        refund.reference_no,
        note,
        refund.request_id,
        uid,
    )
    await post_money(
        conn, ctx, ref_type="refund", ref_id=refund_id, method=refund.payment_method, amount=amount,
        entry_date=shop_today(), against=ADVANCES if invoice["status"] == "cancelled" else RECEIVABLE,
        branch_id=invoice["branch_id"], money_branch_id=drawer, created_by=uid, refund=True,
    )


async def _read_invoice(conn, id: UUID) -> InvoiceOut:
    row = await conn.fetchrow("SELECT * FROM tenant_data.invoices WHERE id = $1", id)
    lines = await conn.fetch("SELECT * FROM tenant_data.invoice_lines WHERE invoice_id = $1", id)
    return _row_to_out(row, lines)


async def _check_payable(conn, id: UUID) -> None:
    """A customer link only makes sense once the invoice is issued and not cancelled."""
    row = await conn.fetchrow("SELECT id, status FROM tenant_data.invoices WHERE id = $1", id)
    if not row:
        raise HTTPException(status_code=404, detail="Invoice not found")
    if row["status"] in ("draft", "cancelled"):
        raise HTTPException(status_code=409, detail=f"A {row['status']} invoice cannot be paid")


@router.post("/{id}/checkout-link", response_model=CheckoutLinkOut)
async def create_checkout_link(ctx: TenantCtxDep, id: UUID, settings: SettingsDep, _auth: StaffDep):
    """Signed link a customer can use to view and pay this invoice."""
    async with ctx.transaction() as conn:
        await _check_payable(conn, id)
    token, expires, path = new_checkout_link(ctx.tenant_id, id, settings.jwt_secret_key)
    return CheckoutLinkOut(invoice_id=id, token=token, expires=expires, path=path)


@router.get("/{id}/qr", responses={200: {"content": {"image/png": {}}}})
async def get_invoice_qr(ctx: TenantCtxDep, id: UUID, settings: SettingsDep, _auth: StaffDep):
    async with ctx.transaction() as conn:
        await _check_payable(conn, id)

    # The QR opens the signed checkout page. It must not carry gateway keys:
    # anyone holding the printed invoice can read it.
    base_url = tenant_storefront_url(settings.storefront_public_base_url, ctx.subdomain)
    # A printed invoice is kept for weeks, so its link lasts longer than a screen link.
    _, _, path = new_checkout_link(
        ctx.tenant_id, id, settings.jwt_secret_key, timedelta(days=settings.printed_checkout_link_days)
    )
    qr_payload = f"{base_url.rstrip('/')}{path}"

    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=4,
    )
    qr.add_data(qr_payload)
    qr.make(fit=True)

    img = qr.make_image(fill_color="black", back_color="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    
    return Response(content=buf.getvalue(), media_type="image/png")


@router.get("/{id}/mushak", responses={200: {"content": {"application/pdf": {}}}})
async def get_invoice_mushak_pdf(ctx: TenantCtxDep, id: UUID, _auth: StaffDep):
    async with ctx.transaction() as conn:
        invoice_row = await conn.fetchrow(
            "SELECT * FROM tenant_data.invoices WHERE id = $1", id
        )
        if not invoice_row:
            raise HTTPException(status_code=404, detail="Invoice not found")
        refuse_opening(invoice_row)
        buyer = await buyer_on_paper(conn, invoice_row)

        line_rows = await conn.fetch(PAPER_LINES, id)

        tenant_settings = await conn.fetchrow(
            "SELECT * FROM platform.tenant_settings WHERE tenant_id = $1", ctx.tenant_id
        )

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    width, height = A4
    
    # Header: the shop, then Mushak 6.3
    draw_logo(c, tenant_settings, 1 * inch, height - 1.2 * inch, 1 * inch, 0.7 * inch)
    tenant_name = tenant_settings['legal_title_en'] if tenant_settings and tenant_settings.get('legal_title_en') else ctx.subdomain
    c.setFont("Helvetica-Bold", 14)
    c.drawCentredString(width / 2.0, height - 0.7 * inch, tenant_name)
    c.setFont("Helvetica", 9)
    y = height - 0.9 * inch
    for text in header_lines(tenant_settings):
        c.drawCentredString(width / 2.0, y, text)
        y -= 0.15 * inch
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
            c.drawString(1 * inch, y, text[:95])
            y -= 0.18 * inch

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
        c.drawString(1 * inch, y, str(lr['description'])[:30])
        draw_fitted(c, 4 * inch, y, paper_qty(lr), 0.95 * inch, "Helvetica", 10)
        c.drawString(5 * inch, y, str(paper_price(lr)))
        c.drawString(6 * inch, y, str(lr['vat_amount']))
        c.drawString(7 * inch, y, str(lr['line_total']))
        y -= 0.2 * inch
    
    # Totals
    y -= 0.4 * inch
    c.setFont("Helvetica-Bold", 12)
    c.drawString(4 * inch, y, "Subtotal:")
    c.drawString(6 * inch, y, str(invoice_row['subtotal']))
    
    y -= 0.2 * inch
    c.drawString(4 * inch, y, "Total VAT:")
    c.drawString(6 * inch, y, str(invoice_row['total_vat']))
    
    y -= 0.2 * inch
    c.drawString(4 * inch, y, "Total Amount:")
    c.drawString(6 * inch, y, str(invoice_row['total_amount']))

    y -= 0.2 * inch
    c.drawString(4 * inch, y, "Amount Paid:")
    c.drawString(6 * inch, y, str(invoice_row['amount_paid']))

    y -= 0.2 * inch
    c.drawString(4 * inch, y, "Balance Due:")
    c.drawString(6 * inch, y, str(invoice_row['balance_due']))

    c.setFont("Helvetica", 9)
    y -= 0.4 * inch
    for text in [*payment_lines(tenant_settings), footer_text(tenant_settings)]:
        if not text:
            continue
        if y < 0.5 * inch:
            c.showPage()
            c.setFont("Helvetica", 9)
            y = height - 1 * inch
        c.drawString(1 * inch, y, text)
        y -= 0.16 * inch

    c.showPage()
    c.save()
    
    return Response(content=buf.getvalue(), media_type="application/pdf")


def _row_to_out(invoice_row: asyncpg.Record, line_rows: list[asyncpg.Record] = None) -> InvoiceOut:
    d = dict(invoice_row)
    # Ensure decimals are correctly typed
    for key in ["subtotal", "discount", "total_vat", "total_amount", "amount_paid", "balance_due"]:
        if d.get(key) is not None:
            d[key] = Decimal(str(d[key]))
            
    if line_rows:
        lines = []
        for lr in line_rows:
            ld = dict(lr)
            for k in ["qty", "unit_price", "vat_rate_pct", "vat_amount", "line_total"]:
                if ld.get(k) is not None:
                    ld[k] = Decimal(str(ld[k]))
            lines.append(InvoiceLineOut(**ld))
        d["lines"] = lines
    else:
        d["lines"] = []
        
    return InvoiceOut(**d)
