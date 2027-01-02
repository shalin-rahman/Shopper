import json
from decimal import ROUND_HALF_UP, Decimal
from uuid import UUID, uuid4
import asyncpg
from fastapi import APIRouter, HTTPException, Response
from schemas import OpeningDueSet, PurchaseReturnCreate, DebitNoteOut, StatementOut, SupplierCreate, SupplierOut, SupplierUpdate
from core.modules import require_module
from core.clock import shop_now
from core.paging import PageDep, fetch_page
from core.tenant_context import TenantCtxDep
from core.dependencies import AccountantDep, BranchDep, ManagerDep
from services import serials
from services.ledger import post_purchase_return
from services.party import SUPPLIER, dues_query, party_with_dues, set_opening_due
from services.payment_settlement import once_per_request, request_id_used
from services.statement_pdf import StatementDep, answer_statement
from services.stock import lock_levels, lock_products, record_movement, return_items, return_serials, same_qty
from services.units import require_qty

router = APIRouter(prefix="/v1/tenant/suppliers", tags=["procurement"], dependencies=[require_module("procurement")])

# Several returns of one order may each be rounded by half a paisa.
_TOTAL_SLACK = Decimal("0.05")

def _row_to_out(row: asyncpg.Record) -> dict:
    d = dict(row)
    if isinstance(d.get("attributes"), str):
        d["attributes"] = json.loads(d["attributes"])
    return d


@router.get("")
async def list_suppliers(ctx: TenantCtxDep, _auth: AccountantDep, response: Response, page: PageDep):
    from core.config import get_settings
    settings = get_settings()

    if ctx.dedicated_db is None and settings.testing:
        from utils.seed_loader import suppliers as seed_suppliers
        return {"items": seed_suppliers(ctx.subdomain or "demo")}

    async with ctx.transaction() as conn:
        await conn.execute("SET LOCAL jit = off")  # compiling the dues query costs more than running it
        rows = await fetch_page(
            conn, response, page, dues_query(SUPPLIER), (None,),
            search=("code", "name_en", "name_bn", "phone"), order="name_en, id",
        )
    return {"items": [SupplierOut(**_row_to_out(r)) for r in rows]}

@router.post("", response_model=SupplierOut, status_code=201)
async def create_supplier(ctx: TenantCtxDep, body: SupplierCreate, _auth: AccountantDep):
    name_en = body.name_en.strip()
    name_bn = (body.name_bn or "").strip() or name_en
    async with ctx.transaction() as conn:
        try:
            made = await conn.fetchrow(
                """
                INSERT INTO tenant_data.suppliers (
                    tenant_id, code, name_en, name_bn, contact_person, phone, email, address,
                    bin, nid, tin, payment_terms_days,
                    trade_license_no, bank_name, bank_branch, bank_account_name, bank_account_no,
                    bank_routing_no, wallet_type, wallet_no, attributes
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12,
                          $13, $14, $15, $16, $17, $18, $19, $20, $21::jsonb)
                RETURNING id
                """,
                ctx.tenant_id,
                body.code.strip(),
                name_en,
                name_bn,
                body.contact_person,
                body.phone,
                body.email,
                body.address,
                body.bin,
                body.nid,
                body.tin,
                body.payment_terms_days,
                body.trade_license_no,
                body.bank_name,
                body.bank_branch,
                body.bank_account_name,
                body.bank_account_no,
                body.bank_routing_no,
                body.wallet_type,
                body.wallet_no,
                json.dumps(body.attributes),
            )
        except asyncpg.exceptions.UniqueViolationError:
            raise HTTPException(status_code=409, detail="Supplier code already exists")
        return _row_to_out(await party_with_dues(conn, SUPPLIER, made["id"]))


@router.patch("/{supplier_id}", response_model=SupplierOut)
async def update_supplier(ctx: TenantCtxDep, supplier_id: UUID, body: SupplierUpdate, _auth: AccountantDep):
    async with ctx.transaction() as conn:
        existing = await conn.fetchrow(
            "SELECT id FROM tenant_data.suppliers WHERE id = $1 FOR NO KEY UPDATE",
            supplier_id,
        )
        if not existing:
            raise HTTPException(status_code=404, detail="Supplier not found")

        await conn.execute(
            """
            UPDATE tenant_data.suppliers
            SET name_en = COALESCE($2, name_en),
                name_bn = COALESCE($3, name_bn),
                contact_person = COALESCE($4, contact_person),
                phone = COALESCE($5, phone),
                email = COALESCE($6, email),
                address = COALESCE($7, address),
                bin = CASE WHEN 'bin' = ANY($11::text[]) THEN $8 ELSE bin END,
                nid = CASE WHEN 'nid' = ANY($11::text[]) THEN $9 ELSE nid END,
                tin = CASE WHEN 'tin' = ANY($11::text[]) THEN $10 ELSE tin END,
                payment_terms_days = CASE WHEN 'payment_terms_days' = ANY($11::text[]) THEN $12
                                          ELSE payment_terms_days END,
                trade_license_no = CASE WHEN 'trade_license_no' = ANY($11::text[]) THEN $13 ELSE trade_license_no END,
                bank_name = CASE WHEN 'bank_name' = ANY($11::text[]) THEN $14 ELSE bank_name END,
                bank_branch = CASE WHEN 'bank_branch' = ANY($11::text[]) THEN $15 ELSE bank_branch END,
                bank_account_name = CASE WHEN 'bank_account_name' = ANY($11::text[]) THEN $16 ELSE bank_account_name END,
                bank_account_no = CASE WHEN 'bank_account_no' = ANY($11::text[]) THEN $17 ELSE bank_account_no END,
                bank_routing_no = CASE WHEN 'bank_routing_no' = ANY($11::text[]) THEN $18 ELSE bank_routing_no END,
                wallet_type = CASE WHEN 'wallet_type' = ANY($11::text[]) THEN $19 ELSE wallet_type END,
                wallet_no = CASE WHEN 'wallet_no' = ANY($11::text[]) THEN $20 ELSE wallet_no END,
                attributes = CASE WHEN 'attributes' = ANY($11::text[]) THEN $21::jsonb ELSE attributes END,
                updated_at = now()
            WHERE id = $1
            """,
            supplier_id,
            body.name_en.strip() if body.name_en is not None else None,
            body.name_bn.strip() if body.name_bn is not None else None,
            body.contact_person,
            body.phone,
            body.email,
            body.address,
            body.bin,
            body.nid,
            body.tin,
            list(body.model_fields_set),
            body.payment_terms_days,
            body.trade_license_no,
            body.bank_name,
            body.bank_branch,
            body.bank_account_name,
            body.bank_account_no,
            body.bank_routing_no,
            body.wallet_type,
            body.wallet_no,
            json.dumps(body.attributes),
        )
        return _row_to_out(await party_with_dues(conn, SUPPLIER, supplier_id))


@router.post("/{supplier_id}/opening-due", response_model=SupplierOut)
async def set_supplier_opening_due(
    ctx: TenantCtxDep, supplier_id: UUID, body: OpeningDueSet, auth: ManagerDep, branch: BranchDep
):
    """What the shop owed this supplier before it used Shopper. Paid like an order; send it again to correct it."""
    return _row_to_out(await set_opening_due(ctx, SUPPLIER, supplier_id, body, auth, branch))


@router.get("/{supplier_id}/statement", response_model=StatementOut)
async def supplier_statement(ctx: TenantCtxDep, supplier_id: UUID, _auth: AccountantDep, choice: StatementDep):
    """Every purchase, return and payment of a range of days, with the balance after each."""
    return await answer_statement(ctx, SUPPLIER, supplier_id, choice)


@router.post("/returns", response_model=DebitNoteOut, status_code=201)
async def create_purchase_return(ctx: TenantCtxDep, body: PurchaseReturnCreate, auth: AccountantDep, branch: BranchDep):
    """
    Creates a Purchase Return (Mushak 6.8) and generates a Debit Note.
    Decreases the stock and what the shop owes the supplier.
    """
    return await once_per_request(body.request_id, lambda: _save_purchase_return(ctx, body, auth, branch))


async def _earlier_purchase_return(conn, body: PurchaseReturnCreate, branch):
    """The debit note this request already made, if any. The caller holds the order's lock."""
    if body.request_id is None:
        return None
    note = await conn.fetchrow("SELECT * FROM tenant_data.debit_notes WHERE request_id = $1", body.request_id)
    if not note:
        return None
    sent = dict(return_items(body.items))
    moved = await conn.fetch(
        """
        SELECT product_id, branch_id, SUM(quantity) AS qty FROM tenant_data.stock_transactions
        WHERE reference_type = 'purchase_return' AND reference_id = $1
        GROUP BY product_id, branch_id
        """,
        note["id"],
    )
    returned = {row["product_id"]: row["qty"] for row in moved}
    if (
        note["po_id"] != body.po_id
        or returned.keys() != sent.keys()
        or not all(same_qty(returned[p], sent[p]) for p in sent)
        or {row["branch_id"] for row in moved} - {await branch.resolve(conn)}
    ):
        raise request_id_used()
    return note


async def _save_purchase_return(ctx, body: PurchaseReturnCreate, auth, branch) -> DebitNoteOut:
    async with ctx.transaction() as conn:
        # 1. Fetch original PO. The lock keeps two returns from both lowering its balance at once.
        po = await conn.fetchrow(
            "SELECT * FROM tenant_data.purchase_orders WHERE id = $1 FOR UPDATE", body.po_id
        )
        # Before the checks below: a repeat finds less, or nothing, left to return.
        earlier = await _earlier_purchase_return(conn, body, branch)
        if earlier:
            return DebitNoteOut(**dict(earlier))
        if not po:
            raise HTTPException(status_code=404, detail="Purchase Order not found")
        # Stock from a PO only arrives on receive, so there is nothing to send back before that.
        if po["status"] not in ("received", "partially_received"):
            raise HTTPException(status_code=400, detail="Only a received purchase order can have a return")

        # 2. Calculate adjustment. Each item is priced at what the PO paid for it, and no
        # product can go back in larger numbers than the PO brought in, less earlier returns.
        items = return_items(body.items)
        numbers = return_serials(body.items)
        # Per product: how much arrived, what the supplier charged for it less the VAT the shop claimed, and that VAT.
        on_po: dict[UUID, tuple[Decimal, Decimal, Decimal]] = {}
        units, marked = {}, {}
        for line in await conn.fetch(
            """
            SELECT l.product_id, p.unit, p.has_serials, SUM(l.qty) AS qty,
                   SUM(l.goods_value + CASE WHEN r.vat_claimed THEN 0 ELSE l.vat_amount END) AS cost,
                   SUM(CASE WHEN r.vat_claimed THEN l.vat_amount ELSE 0 END) AS vat
            FROM tenant_data.purchase_receipt_lines l
            JOIN tenant_data.purchase_receipts r ON r.id = l.receipt_id
            JOIN tenant_data.products p ON p.id = l.product_id
            WHERE r.po_id = $1 GROUP BY l.product_id, p.unit, p.has_serials
            """,
            body.po_id,
        ):
            units[line["product_id"]] = line["unit"]
            marked[line["product_id"]] = line["has_serials"]
            on_po[line["product_id"]] = (line["qty"], line["cost"], line["vat"])
        returned = {
            row["product_id"]: Decimal(str(row["qty"]))
            for row in await conn.fetch(
                """
                SELECT st.product_id, SUM(st.quantity) AS qty
                FROM tenant_data.stock_transactions st
                JOIN tenant_data.debit_notes d ON d.id = st.reference_id
                WHERE st.reference_type = 'purchase_return' AND d.po_id = $1
                GROUP BY st.product_id
                """,
                body.po_id,
            )
        }
        for product_id, qty in items:
            if product_id not in on_po:
                raise HTTPException(status_code=400, detail=f"Product {product_id} is not on this purchase order")
            left = on_po[product_id][0] - returned.get(product_id, Decimal("0"))
            require_qty(units[product_id], qty, left)
            serials.require_marked(marked[product_id], numbers[product_id])
            serials.require_at_most(qty, numbers[product_id])
            if qty > left:
                raise HTTPException(
                    status_code=400,
                    detail=f"Return of product {product_id} is more than the purchase order has left to return",
                )

        await lock_products(conn, [product_id for product_id, _ in items])
        # Other cost (transport, labour) is not the supplier's to give back.
        total_taxable = sum((qty * on_po[p][1] / on_po[p][0] for p, qty in items), Decimal("0"))
        total_vat = sum((qty * on_po[p][2] / on_po[p][0] for p, qty in items), Decimal("0"))
        # In whole paisa, like the order, so that what is left of it can be paid in full.
        total_taxable = total_taxable.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        total_vat = total_vat.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        back = dict(items)
        if all(
            returned.get(product_id, Decimal("0")) + back.get(product_id, Decimal("0")) == received
            for product_id, (received, _, _) in on_po.items()
        ):
            # Everything is back, so the supplier must have credited exactly what was charged.
            earlier = await conn.fetchrow(
                """
                SELECT COALESCE(SUM(adjustment_amount_taxable), 0) AS taxable,
                       COALESCE(SUM(adjustment_amount_vat) FILTER (WHERE credited IS NOT NULL), 0) AS vat
                FROM tenant_data.debit_notes WHERE po_id = $1
                """,
                body.po_id,
            )
            slack = sum(cost for _, cost, _ in on_po.values()) - earlier["taxable"] - total_taxable
            if abs(slack) <= _TOTAL_SLACK:
                total_taxable += slack
            slack = sum(vat for _, _, vat in on_po.values()) - earlier["vat"] - total_vat
            if abs(slack) <= _TOTAL_SLACK:
                total_vat += slack
        total_adjustment = total_taxable + total_vat
        # note_no is unique per tenant, so it comes from the note's own id, not the PO's.
        note_id = uuid4()
        note_no = f"DN-{shop_now().strftime('%Y%m%d')}-{note_id.hex[:8].upper()}"

        # 3. Insert Debit Note (Mushak 6.8)
        dn_row = await conn.fetchrow(
            """
            INSERT INTO tenant_data.debit_notes (
                id, tenant_id, note_no, reason, reference_id, po_id, supplier_id,
                adjustment_amount_taxable, adjustment_amount_vat, total_adjustment, credited, request_id
            ) VALUES ($1, $2, $3, $4, $5, $5, $6, $7, $8, $9, $9, $10)
            RETURNING *
            """,
            note_id, ctx.tenant_id, note_no, body.reason, body.po_id, po["supplier_id"],
            total_taxable, total_vat, total_adjustment, body.request_id
        )

        await conn.execute(
            """
            UPDATE tenant_data.purchase_orders
            SET total_amount = GREATEST(total_amount - $1, 0),
                received_total = CASE WHEN received_total IS NOT NULL THEN GREATEST(received_total - $1, 0) END,
                balance_due = GREATEST(balance_due - $1, 0),
                updated_at = now()
            WHERE id = $2
            """,
            total_adjustment, body.po_id
        )

        # 4. Update Stock (Record stock leaving the warehouse)
        branch_id = await branch.resolve(conn)
        await lock_levels(conn, branch_id, [product_id for product_id, _ in items])
        for product_id, qty in items:
            sent = await serials.take(conn, branch_id, product_id, numbers[product_id])
            tx = await record_movement(
                conn, ctx, branch_id, product_id, "out", qty, "purchase_return", dn_row["id"],
                f"Purchase Return: {note_no}", numbered=len(sent),
            )
            await serials.log(conn, ctx, sent, "sent_back", tx_id=tx["id"])
        await post_purchase_return(
            conn, ctx, note_id=dn_row["id"], credited=total_adjustment, vat=total_vat,
            text=f"Return to supplier {note_no}", branch_id=branch_id, created_by=auth["uid"],
        )

    return DebitNoteOut(**dict(dn_row))


# Last, so that no fixed path is taken for an id.
@router.get("/{supplier_id}", response_model=SupplierOut)
async def get_supplier(ctx: TenantCtxDep, supplier_id: UUID, _auth: AccountantDep):
    async with ctx.transaction() as conn:
        row = await party_with_dues(conn, SUPPLIER, supplier_id)
    return _row_to_out(row)
