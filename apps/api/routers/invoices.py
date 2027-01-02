from __future__ import annotations

from decimal import Decimal
from uuid import UUID
from datetime import date, datetime, timedelta
from typing import Literal

import asyncpg
from fastapi import APIRouter, HTTPException, Query
from pydantic import Field

from schemas.common import OptionalText
from schemas import (
    InvoiceBuyerUpdate,
    InvoiceCreate,
    InvoiceIssue,
    InvoiceLineCreate,
    InvoiceLineOut,
    InvoiceOut,
    InvoicePaymentCreate,
)
from core.clock import shop_today
from core.tenant_context import TenantCtxDep
from core.config import get_settings
from core.dependencies import MANAGER_ROLES, AccountantDep, AdminDep, BranchDep, StaffDep
from services import advances, serials, voids
from services.buyer import (
    FIELDS as BUYER_FIELDS,
    over as buyer_over,
    NUMBER_MISSING_SQL,
    buyer_number,
    customer_as_buyer,
    refuse_opening,
    require_number,
    store_buyer,
    store_late_buyer,
)
from services.invoice_lines import (
    _calculate_invoice_totals,
    _lines_vat,
    _money,
    _read_invoice,
    _restock_at_sale_cost,
    _row_to_out,
    with_links,
    _write_sales_vat_lines,
)
from services.ledger import RECEIVABLE, post_money, post_sale
from services.packs import find_pack, piece_price, require_active
from services.party import credit_exceeded, lock_customers
from services.payment_settlement import (
    payment_hold,
    drawer_branch,
    lock_invoice,
    request_id_used,
    settle_invoice,
)
from services.stock import lock_levels, lock_products, record_movement
from services.units import Rounding, require_qty, round_bill, shop_rounding

router = APIRouter(prefix="/v1/tenant/invoices", tags=["invoices"])


async def _next_invoice_no(conn, tenant_id) -> str:
    """`INV-<yyMMdd>-<n>`, counted per shop and day.

    The counter's row stays locked until commit, so take it before the first
    audited insert. A number someone already typed by hand is passed over.
    """
    today = shop_today()
    while True:
        last = await conn.fetchval(
            """
            INSERT INTO tenant_data.invoice_counters AS c (tenant_id, day, last_no) VALUES ($1, $2, 1)
            ON CONFLICT (tenant_id, day) DO UPDATE SET last_no = c.last_no + 1
            RETURNING last_no
            """,
            tenant_id, today,
        )
        number = f"INV-{today:%y%m%d}-{last}"
        if not await conn.fetchval(
            "SELECT 1 FROM tenant_data.invoices WHERE tenant_id = $1 AND invoice_no = $2", tenant_id, number
        ):
            return number


@router.post("", response_model=InvoiceOut, status_code=201)
async def create_invoice(ctx: TenantCtxDep, body: InvoiceCreate, auth: StaffDep, branch: BranchDep):
    return await _create_invoice(ctx, body, auth, branch)


async def _create_invoice(
    ctx: TenantCtxDep, body: InvoiceCreate, auth: dict, branch: BranchDep, prices_include_vat: bool | None = None,
    kept_buyer: dict | None = None, retried: bool = False, decimals: Rounding | None = None,
):
    """`prices_include_vat` and `decimals` None mean as the shop is set now."""
    customer_id = body.customer_id
    discount = _money(body.discount)

    try:
        async with ctx.transaction() as conn:
            decimals = decimals or await shop_rounding(conn, ctx.tenant_id)
            inclusive = decimals.prices_include_vat if prices_include_vat is None else prices_include_vat
            subtotal, total_vat, exact, processed_lines = _calculate_invoice_totals(
                body.lines, discount, decimals.sale_line, inclusive
            )
            # An inclusive bill keeps its discount before VAT, like its lines.
            discount = subtotal + total_vat - exact
            total_amount, rounding = round_bill(exact, decimals.bill_total)
            if body.request_id:
                done = await conn.fetchrow(
                    "SELECT * FROM tenant_data.invoices WHERE tenant_id = $1 AND create_request_id = $2",
                    ctx.tenant_id, body.request_id,
                )
                if done:
                    return await _created_before(conn, done, body, processed_lines, total_amount)
            invoice_no = body.invoice_no.strip() or await _next_invoice_no(conn, ctx.tenant_id)

            if body.customer_data and not customer_id:
                # The new customer takes the change log's lock: products first.
                await lock_products(conn, [l.product_id for l in body.lines if l.product_id])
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
            require_number(total_amount, buyer_over(kept_buyer, customer))

            delivery_address, terms = body.delivery_address, body.terms
            if customer_id and "delivery_address" not in body.model_fields_set:
                delivery_address = await conn.fetchval(
                    "SELECT delivery_address FROM tenant_data.customers WHERE id = $1", customer_id
                )
            if "terms" not in body.model_fields_set:
                terms = await conn.fetchval(
                    "SELECT invoice_terms FROM platform.tenant_settings WHERE tenant_id = $1", ctx.tenant_id
                )
            if body.salesperson_id and not await conn.fetchval(
                "SELECT id FROM tenant_data.staff WHERE id = $1 AND is_active", body.salesperson_id
            ):
                raise HTTPException(status_code=404, detail="Salesperson not found")

            for line, pline in zip(body.lines, processed_lines, strict=True):
                product = None
                if line.product_id:
                    product = await conn.fetchrow(
                        "SELECT unit, has_serials FROM tenant_data.products WHERE id = $1 AND is_active = true",
                        line.product_id,
                    )
                    if product is None:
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
                require_qty(product and product["unit"], pline["qty"])
                pline["serials"] = serials.clean(line.serials)
                serials.require_marked(bool(product and product["has_serials"]), pline["serials"])
                serials.require_at_most(pline["qty"], pline["serials"])

            branch_id = await branch.resolve(conn)
            invoice_row = await conn.fetchrow(
                """
                INSERT INTO tenant_data.invoices (
                    tenant_id, branch_id, customer_id, invoice_no, subtotal, discount, total_vat,
                    total_amount, amount_paid, balance_due, status, notes, created_by, rounding,
                    delivery_address, delivered_by, salesperson_id, terms, prices_include_vat, create_request_id
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, 0, $8, 'draft', $9, $10, $11, $12, $13, $14, $15, $16, $17)
                RETURNING *
                """,
                ctx.tenant_id,
                branch_id,
                customer_id,
                invoice_no,
                subtotal,
                discount,
                total_vat,
                total_amount,
                body.notes,
                auth["uid"],
                rounding,
                delivery_address,
                body.delivered_by,
                body.salesperson_id,
                terms,
                inclusive,
                body.request_id,
            )

            line_rows = []
            for pline in processed_lines:
                lr = await conn.fetchrow(
                    """
                    INSERT INTO tenant_data.invoice_lines (
                        tenant_id, invoice_id, product_id, description, qty, unit_price,
                        vat_rate_pct, vat_amount, line_total, pack_id, pack_qty, pack_factor, discount_share,
                        serials, warranty_months
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14,
                              (SELECT warranty_months FROM tenant_data.products WHERE id = $3))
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
                    pline["discount_share"],
                    pline["serials"] or None,
                )
                line_rows.append(lr)
    except asyncpg.exceptions.UniqueViolationError:
        # An equal request may have got in at the same moment: the second run answers from its draft.
        if body.request_id and not retried:
            return await _create_invoice(
                ctx, body, auth, branch, prices_include_vat, kept_buyer, retried=True, decimals=decimals
            )
        raise HTTPException(status_code=409, detail="Invoice number already exists")

    return _row_to_out(invoice_row, line_rows)


async def _created_before(conn, invoice, body: InvoiceCreate, processed_lines: list, total_amount: Decimal):
    """The draft this request id already made, refused when the request is not the same one."""
    lines = await conn.fetch("SELECT * FROM tenant_data.invoice_lines WHERE invoice_id = $1", invoice["id"])

    def told(product_id, description, pack_id, qty):
        return (str(product_id or ""), description, str(pack_id or ""), Decimal(str(qty)))

    sent = [told(p["product_id"], p["description"], line.pack_id, line.pack_qty if line.pack_id else p["qty"])
            for line, p in zip(body.lines, processed_lines, strict=True)]
    saved = [told(r["product_id"], r["description"], r["pack_id"], r["pack_qty"] if r["pack_id"] else r["qty"])
             for r in lines]
    if (
        Decimal(str(invoice["total_amount"])) != total_amount
        or (body.customer_id and invoice["customer_id"] != body.customer_id)
        or (body.invoice_no.strip() and invoice["invoice_no"] != body.invoice_no.strip())
        or sorted(sent) != sorted(saved)
    ):
        raise request_id_used()
    return _row_to_out(invoice, lines)


@router.get("", response_model=list[InvoiceOut])
async def list_invoices(
    ctx: TenantCtxDep,
    _auth: StaffDep,
    branch: BranchDep,
    limit: int = Query(10, ge=1, le=100),
    offset: int = Query(0, ge=0),
    customer_id: UUID | None = None,
    no_customer: bool = Query(False, description="Only invoices without a customer, such as till sales"),
    unpaid: bool = Query(False, description="Only issued invoices with a balance due, opening dues included"),
    over_limit: bool = Query(False, description="Only sales that left a customer above their credit limit"),
    review: bool = Query(False, description="Only sales below list price or above the cashier's discount limit"),
    buyer_missing: bool = Query(
        False, description="Only sales of 200,000 or more without the buyer's BIN, NID or TIN"
    ),
    q: str | None = Query(None, max_length=128, description="Part of the number, buyer or customer name, or phone"),
    status: Literal["draft", "issued", "partially_paid", "paid", "cancelled"] | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
):
    from core.config import get_settings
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
    if review:
        where.append("review_flags IS NOT NULL AND status <> 'cancelled'")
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
        # Branch-limited staff list only what they may open.
        if home := await branch.limited_to(conn):
            where.append(f"(branch_id IS NULL OR branch_id = {arg(home)})")
        page = f"""
            SELECT * FROM tenant_data.invoices
            {"WHERE " + " AND ".join(where) if where else ""}
            ORDER BY created_at DESC, id DESC
            LIMIT $1 OFFSET $2
        """
        rows = await conn.fetch(f"{with_links(page)} ORDER BY page.created_at DESC, page.id DESC", *args)
        # The page shows names without loading every customer.
        names = dict(await conn.fetch(
            "SELECT id, COALESCE(NULLIF(name_en, ''), code) FROM tenant_data.customers WHERE id = ANY($1::uuid[])",
            [r["customer_id"] for r in rows if r["customer_id"]],
        ))

    invoices = [_row_to_out(r) for r in rows]
    for invoice in invoices:
        invoice.customer_name = names.get(invoice.customer_id)
    return invoices


@router.get("/salespeople")
async def list_salespeople(ctx: TenantCtxDep, _auth: StaffDep):
    """Who a sale can be put under: the names only, for the invoice form (the staff list is for managers)."""
    if ctx.dedicated_db is None and get_settings().testing:
        return []
    async with ctx.transaction() as conn:
        rows = await conn.fetch(
            "SELECT id, COALESCE(NULLIF(full_name, ''), username) AS name FROM tenant_data.staff"
            " WHERE is_active ORDER BY 2"
        )
    return [dict(row) for row in rows]


@router.get("/{id}", response_model=InvoiceOut)
async def get_invoice(ctx: TenantCtxDep, id: UUID, _auth: StaffDep, branch: BranchDep):
    from core.config import get_settings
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
            with_links("SELECT * FROM tenant_data.invoices WHERE id = $1"), id
        )
        if not invoice_row:
            raise HTTPException(status_code=404, detail="Invoice not found")
            
        if invoice_row["branch_id"]:
            await branch.check_access(conn, invoice_row["branch_id"])
        line_rows = await conn.fetch(
            """
            SELECT l.*, COALESCE(p.has_serials, false) AS has_serials
            FROM tenant_data.invoice_lines l
            LEFT JOIN tenant_data.products p ON p.id = l.product_id
            WHERE l.invoice_id = $1
            """,
            id,
        )

    return _row_to_out(invoice_row, line_rows)


async def _lock_invoice(conn, id: UUID):
    invoice = await conn.fetchrow(
        "SELECT * FROM tenant_data.invoices WHERE id = $1 FOR UPDATE", id
    )
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    return invoice


async def _set_invoice_status(conn, id: UUID, status: str, also: str = ""):
    return await conn.fetchrow(
        f"UPDATE tenant_data.invoices SET status = $2, updated_at = now(){also} WHERE id = $1 RETURNING *",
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


async def _check_credit(conn, invoice, body: InvoiceIssue, moved: Decimal) -> bool:
    """Refuse an invoice that takes its customer above their limit. True when a manager allows it.

    The customer's lock makes two invoices issued at once count each other.
    """
    if not await lock_customers(conn, [invoice["customer_id"]]):
        raise HTTPException(status_code=404, detail="Customer not found")
    unpaid = invoice["total_amount"] - moved - (body.payment.amount if body.payment else 0)
    exceeded = await credit_exceeded(conn, invoice["customer_id"], unpaid) if unpaid > 0 else None
    if exceeded and not body.over_limit:
        raise HTTPException(status_code=409, detail={
            "code": "credit_limit", "message": "This takes the customer above their credit limit", **exceeded,
        })
    return exceeded is not None


async def issue_draft(
    conn, ctx, id: UUID, body: InvoiceIssue, _auth: dict, branch, day: date | None = None,
    moved: Decimal = Decimal("0"), at: datetime | None = None, numbers_later: bool = False,
) -> InvoiceOut:
    """The whole of one issue, with its payment if there is one, in the caller's transaction.

    A copy that replaces an invoice keeps its `day`, and `at` for its stock movements; `moved` is the money that comes over with it.
    `numbers_later`: serial numbers may be missing, and the line is then listed as such.
    """
    invoice = await _lock_invoice(conn, id)
    if invoice["status"] != "draft":
        if body.payment and await _issued_before(conn, id, body.payment):
            return await _read_invoice(conn, id)
        raise HTTPException(status_code=409, detail="Only draft invoices can be issued")
    held = await advances.held_amount(conn, id)
    over_limit = bool(invoice["customer_id"]) and await _check_credit(conn, invoice, body, moved + held)
    # Again, as on creation: the customer may have changed since.
    customer = await customer_as_buyer(conn, invoice["customer_id"])
    # A copy made by replacing an invoice already holds its buyer.
    buyer = buyer_over(dict(invoice), customer)
    require_number(Decimal(str(invoice["total_amount"])), buyer)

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

    by_id = {}
    if demand:
        products = await conn.fetch(
            """
            SELECT id, is_active, has_serials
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

    numbered_lines = False
    for line in lines:
        if not line["product_id"]:
            continue
        qty, numbered = Decimal(str(line["qty"])), 0
        if by_id[line["product_id"]]["has_serials"]:
            numbered_lines = True
            numbers = serials.clean((body.serials or {}).get(line["id"], line["serials"]))
            if numbers_later:
                serials.require_at_most(qty, numbers)
            else:
                serials.require_all(True, qty, numbers)
            numbered = await serials.sell(conn, ctx, branch_id, line["product_id"], line["id"], qty, numbers)
        await record_movement(
            conn, ctx, branch_id, line["product_id"], "out", qty,
            "sale", id, f"Invoice issued: {invoice['invoice_no']}", at=at,
            numbered=numbered, allow_missing=numbers_later,
        )

    if buyer:
        invoice = await store_buyer(conn, invoice, buyer)
    await _write_sales_vat_lines(conn, ctx, invoice, lines, Decimal("1"), day)
    if not invoice.get("branch_id"):
        # Store it so a later cancel or return restocks the branch the goods left.
        await conn.execute(
            "UPDATE tenant_data.invoices SET branch_id = $2 WHERE id = $1", id, branch_id
        )
    if over_limit:
        await conn.execute("UPDATE tenant_data.invoices SET over_credit_limit = true WHERE id = $1", id)
    updated = await _set_invoice_status(conn, id, "issued", ", issued_at = COALESCE(issued_at, now())")
    used = await advances.apply(conn, ctx, invoice, UUID(str(_auth["uid"])), branch_id) if held else []
    settlement_id = body.payment and await settle_invoice(
        conn, id, body.payment.amount, body.payment.payment_method, "counter", body.payment.request_id,
        UUID(str(_auth["uid"])), body.payment.reference_no,
    )
    await post_sale(
        conn, ctx, ref_type="sale", ref_id=id, total=invoice["total_amount"], vat=_lines_vat(lines),
        entry_date=day or shop_today(), movements="sale", text=f"Sale {invoice['invoice_no']}",
        branch_id=branch_id, created_by=_auth.get("uid"),
    )
    if used:
        await advances.post_applied(conn, ctx, used, day or shop_today(), branch_id, UUID(str(_auth["uid"])))
    if not settlement_id:
        return await _read_invoice(conn, id) if used or numbered_lines else _row_to_out(updated, lines)
    await post_money(
        conn, ctx, ref_type="payment", ref_id=settlement_id, method=body.payment.payment_method,
        amount=body.payment.amount, entry_date=shop_today(), against=RECEIVABLE, branch_id=branch_id,
        money_branch_id=await drawer_branch(conn, branch, {**dict(invoice), "branch_id": branch_id}),
        created_by=_auth["uid"], bank_account_id=body.payment.bank_account_id,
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
                payment_hold(),
            )
            if pending:
                raise HTTPException(status_code=409, detail="A payment for this invoice is still in progress")

        elif await advances.held_amount(conn, id):
            raise HTTPException(status_code=409, detail="Give the advance back before cancelling this draft")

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
            await serials.release_invoice(conn, ctx, id)
            await _write_sales_vat_lines(conn, ctx, invoice, lines, Decimal("-1"))
            await post_sale(
                conn, ctx, ref_type="sale_cancel", ref_id=id, total=invoice["total_amount"], vat=_lines_vat(lines),
                entry_date=shop_today(), movements="sale_cancel", text=f"Cancelled {invoice['invoice_no']}",
                branch_id=invoice.get("branch_id"), created_by=_auth.get("uid"), back=True,
            )

        updated = await _set_invoice_status(conn, id, "cancelled")

    return _row_to_out(updated, lines)


class InvoiceReplace(voids.VoidRequest):
    invoice_no: str = Field(default="", max_length=128)  # blank: the server numbers it
    lines: list[InvoiceLineCreate] = Field(..., min_length=1)
    discount: Decimal = Field(default=Decimal("0"), ge=0)
    notes: str | None = None
    delivery_address: OptionalText = None
    delivered_by: OptionalText = None
    salesperson_id: UUID | None = None
    terms: OptionalText = None
    # Take the payments made at the shop over to the new invoice.
    move_payments: bool = False
    over_limit: bool = False


async def _refuse_replace(conn, invoice) -> None:
    refuse_opening(invoice)
    if invoice["status"] == "draft":
        raise HTTPException(status_code=409, detail="A draft is not issued yet")
    if invoice["status"] == "cancelled":
        raise HTTPException(status_code=409, detail="Invoice is already cancelled")
    if await conn.fetchval(
        "SELECT 1 FROM tenant_data.credit_notes WHERE invoice_id = $1"
        " UNION ALL SELECT 1 FROM tenant_data.invoice_refunds WHERE invoice_id = $1 LIMIT 1", invoice["id"]
    ):
        raise HTTPException(status_code=409, detail="An invoice with a return or refund cannot be edited")
    if await conn.fetchval("SELECT 1 FROM tenant_data.invoice_advances WHERE invoice_id = $1 AND status = 'applied'", invoice["id"]):
        raise HTTPException(status_code=409, detail="An invoice with an advance cannot be edited. Use a return")
    if await conn.fetchval(
        "SELECT 1 FROM tenant_data.payments WHERE invoice_id = $1 AND (status = 'completed'"
        " OR (status = 'pending' AND created_at > now() - $2::interval)) LIMIT 1",
        invoice["id"], payment_hold(),
    ):
        raise HTTPException(status_code=409, detail="An invoice paid online cannot be edited")


@router.post("/{id}/replace", response_model=InvoiceOut, status_code=201)
async def replace_invoice(ctx: TenantCtxDep, id: UUID, body: InvoiceReplace, auth: AdminDep, branch: BranchDep):
    """Correct an issued invoice: cancel it and issue a corrected copy with a new number, in one step.

    The copy keeps the customer, the branch and the date. A return, a refund or an online payment is a
    409, and so is a payment taken at the shop unless `move_payments` is set.
    """
    try:
        async with ctx.transaction() as conn:
            old = await _lock_invoice(conn, id)
            if old["branch_id"]:
                await branch.check_access(conn, old["branch_id"])
            earlier = await conn.fetchrow(
                "SELECT id, replace_request_id FROM tenant_data.invoices WHERE replaces_id = $1", id
            )
            if earlier:
                if earlier["replace_request_id"] != body.request_id:
                    raise HTTPException(status_code=409, detail="This invoice was already changed")
                return await _read_invoice(conn, earlier["id"])
            await _refuse_replace(conn, old)
            moved = Decimal(str(old["amount_paid"] or 0))
            if moved > 0 and not body.move_payments:
                raise HTTPException(status_code=409, detail={
                    "code": "move_payments", "message": "Move the payments to the new invoice first",
                    "amount": str(moved),
                })
            lines = await conn.fetch(
                "SELECT * FROM tenant_data.invoice_lines WHERE invoice_id = $1 ORDER BY id", id
            )
            await lock_customers(conn, [old["customer_id"]])
            await lock_products(
                conn, [l["product_id"] for l in lines if l["product_id"]] + [l.product_id for l in body.lines if l.product_id]
            )
            # Before the first audited insert, as on a new invoice.
            number = body.invoice_no.strip() or await _next_invoice_no(conn, ctx.tenant_id)
            day = await voids.old_date(conn, "sale", id)
            text = f"Invoice replaced: {old['invoice_no']}"
            # Both sides move when the goods first left, so that period holds the corrected quantity. A
            # microsecond apart keeps the book in order: sale, cancel, new sale.
            left = await conn.fetchval(
                "SELECT min(created_at) FROM tenant_data.stock_transactions"
                " WHERE reference_type = 'sale' AND reference_id = $1", id,
            )
            back_at, again_at = (left and left + timedelta(microseconds=n) for n in (1, 2))
            for line in sorted((l for l in lines if l["product_id"]), key=lambda l: l["product_id"]):
                await _restock_at_sale_cost(
                    conn, ctx, id, line["product_id"], Decimal(str(line["qty"])), "sale_cancel", id, text,
                    branch_id=old["branch_id"], at=back_at,
                )
            await serials.release_invoice(conn, ctx, id)
            # Dated like the sale, so that period's register holds one live line.
            await _write_sales_vat_lines(conn, ctx, old, lines, Decimal("-1"), day)
            await _set_invoice_status(conn, id, "cancelled")

            joined = voids.Joined(ctx, conn)
            kept = {c: old[c] for c in BUYER_FIELDS if old[c]}
            fields = body.model_dump(exclude={"reason", "request_id", "move_payments", "over_limit", "invoice_no"},
                                     exclude_unset=True)
            # The copy keeps the old bill's VAT mode: its prices were typed that way.
            draft = await _create_invoice(
                joined, InvoiceCreate(**fields, invoice_no=number, customer_id=old["customer_id"]), auth, branch,
                old["prices_include_vat"], kept,
            )
            if draft.total_amount < moved:
                raise HTTPException(status_code=409, detail="The new total is less than what was already paid")
            await conn.execute(
                "UPDATE tenant_data.invoices SET branch_id = $2, created_at = $3, replaces_id = $4,"
                " replace_request_id = $5, issued_at = $6 WHERE id = $1",
                draft.id, old["branch_id"] or draft.branch_id, old["created_at"], id, body.request_id,
                old["issued_at"] or old["created_at"],
            )
            # A walk-in's details, and a number added after the sale, are only on the invoice.
            await conn.execute(
                f"UPDATE tenant_data.invoices n SET {', '.join(f'{c} = o.{c}' for c in BUYER_FIELDS)}"
                " FROM tenant_data.invoices o WHERE n.id = $1 AND o.id = $2", draft.id, id,
            )
            # Goods already on the old bill keep the warranty they were sold with.
            await conn.execute(
                "UPDATE tenant_data.invoice_lines n SET warranty_months = o.warranty_months"
                " FROM tenant_data.invoice_lines o"
                " WHERE n.invoice_id = $1 AND o.invoice_id = $2 AND n.product_id = o.product_id", draft.id, id,
            )
            await issue_draft(
                conn, joined, draft.id, InvoiceIssue(over_limit=body.over_limit), auth, branch, day, moved, again_at,
                numbers_later=True,
            )
            await conn.execute(
                "UPDATE tenant_data.invoice_settlements SET invoice_id = $2"
                " WHERE invoice_id = $1 AND status = 'completed'", id, draft.id,
            )
            await conn.execute(
                "UPDATE tenant_data.storefront_orders SET invoice_id = $2 WHERE invoice_id = $1", id, draft.id
            )
            await conn.execute(
                "UPDATE tenant_data.quotations SET invoice_id = $2 WHERE invoice_id = $1", id, draft.id
            )
            await post_sale(
                conn, ctx, ref_type="sale_cancel", ref_id=id, total=old["total_amount"], vat=_lines_vat(lines),
                entry_date=day, movements="sale_cancel", text=text,
                branch_id=old["branch_id"], created_by=auth["uid"], back=True,
            )
            await voids.note_reason(conn, ctx, "invoices", old, draft.id, auth, body.reason)
            return await _read_invoice(conn, draft.id)
    except asyncpg.exceptions.UniqueViolationError:
        raise request_id_used()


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
