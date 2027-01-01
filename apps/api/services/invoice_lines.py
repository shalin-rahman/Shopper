"""Invoice helpers used by more than one invoice router: totals, VAT lines, restock, refunds, reading."""
from __future__ import annotations

from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal
from uuid import UUID

import asyncpg
from fastapi import HTTPException

from schemas import InvoiceLineCreate, InvoiceLineOut, InvoiceOut, ReturnRefund
from core.clock import shop_today
from services.buyer import buyer_number
from services.ledger import ADVANCES, RECEIVABLE, post_money
from services.payment_settlement import drawer_branch, request_id_used
from services.stock import main_branch_id, record_movement


def _money(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _line_subtotal(line) -> Decimal:
    """The line's amount before VAT, as stored when it was sold."""
    return Decimal(str(line["line_total"])) - Decimal(str(line["vat_amount"]))


def _lines_vat(lines) -> Decimal:
    return sum((Decimal(str(line["vat_amount"])) for line in lines), Decimal("0"))


def _calculate_invoice_totals(
    lines: list[InvoiceLineCreate], discount: Decimal = Decimal("0"), decimals: int = 2,
    inclusive: bool = False,
) -> tuple[Decimal, Decimal, Decimal, list[dict]]:
    """Subtotal, VAT, the total before the bill is rounded, and the lines. Each line keeps `decimals`."""
    amounts = [line.amount(decimals) for line in lines]
    subtotal = sum(amounts, Decimal("0"))
    if discount > subtotal:
        raise HTTPException(status_code=400, detail="Discount cannot exceed the invoice subtotal")

    total_vat = net_total = net_discount = Decimal("0")
    processed_lines = []
    for line, amount, share in zip(lines, amounts, share_discount(amounts, discount), strict=True):
        rate = Decimal(str(line.vat_rate_pct))
        if inclusive:
            # The price holds the VAT. What is stored is still "before VAT" plus VAT.
            line_vat = _money((amount - share) * rate / (Decimal("100") + rate))
            net = amount - _money(amount * rate / (Decimal("100") + rate))
            share = net - (amount - share - line_vat)
        else:
            line_vat = _money((amount - share) * rate / Decimal("100"))
            net = amount
        total_vat += line_vat
        net_total += net
        net_discount += share
        processed_lines.append({
            **line.model_dump(),
            "vat_amount": line_vat,
            "line_total": net + line_vat,
            "discount_share": share,
        })

    # An exclusive bill keeps the discount as typed; an inclusive one keeps it before VAT, like its lines.
    stored_discount = net_discount if inclusive else discount
    return net_total, total_vat, net_total + total_vat - stored_discount, processed_lines


def share_discount(values: list[Decimal], discount: Decimal) -> list[Decimal]:
    """Each line's share of the bill discount, by value, to the paisa (D44). VAT is on value less share.

    What rounding leaves over goes to the largest line, or on to the next if a share
    would pass its line's value. Same rule as the web and the till (discount_vat.json).
    """
    total = sum(values, Decimal("0"))
    discount = _money(discount)
    if not discount or not total:
        return [Decimal("0.00")] * len(values)
    shares = [_money(discount * value / total) for value in values]
    left = discount - sum(shares, Decimal("0"))
    for i in sorted(range(len(values)), key=lambda i: -values[i]):
        step = max(-shares[i], min(left, values[i] - shares[i]))
        shares[i] += step
        left -= step
    return shares


def line_discounts(lines, discount: Decimal) -> tuple[list[Decimal], bool]:
    """A saved invoice's discount by line, and whether its VAT was worked out after it.

    Lines saved before the share was stored had VAT on the full value.
    """
    stored = [line.get("discount_share") for line in lines]
    if any(share is None for share in stored):
        return _split_discount([_line_subtotal(l) for l in lines], discount), False
    return [Decimal(str(share)) for share in stored], True


def _split_discount(subtotals: list[Decimal], discount: Decimal) -> list[Decimal]:
    """Invoices saved before D44: share by subtotal, the last line takes the remainder."""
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


async def _write_sales_vat_lines(conn, ctx, invoice, lines, sign: Decimal, day: date | None = None) -> None:
    """Mushak 6.3 lines for an issue (sign 1) or its reversal on cancel (sign -1)."""
    discounts, vat_after_discount = line_discounts(lines, Decimal(str(invoice["discount"] or 0)))
    for line, discount in zip(lines, discounts, strict=True):
        subtotal = _line_subtotal(line)
        total = Decimal(str(line["line_total"])) - discount
        if vat_after_discount:
            subtotal -= discount  # 6.3 shows the value VAT was worked out on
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
            day or shop_today(),
            invoice.get("buyer_name_en"),
            line["description"],
            sign * Decimal(str(line["qty"])),
            sign * subtotal,
            sign * Decimal(str(line["vat_amount"])),
            sign * discount,
            sign * total,
            line["product_id"],
            invoice.get("buyer_name_bn"),
            buyer_number(invoice),
        )


async def _restock_at_sale_cost(
    conn, ctx, invoice_id: UUID, product_id: UUID, qty: Decimal,
    reference_type: str, reference_id: UUID, notes: str,
    branch_id: UUID | None = None, at: datetime | None = None,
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
        unit_cost=Decimal(str(unit_cost or 0)), at=at,
    )


async def _earlier_refund(conn, request_id: UUID, invoice_id: UUID):
    """The refund this request already made, if any. The caller holds the invoice lock."""
    row = await conn.fetchrow(
        "SELECT invoice_id, credit_note_id FROM tenant_data.invoice_refunds WHERE request_id = $1", request_id
    )
    if row and row["invoice_id"] != invoice_id:
        raise request_id_used()
    return row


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
        bank_account_id=refund.bank_account_id,
    )


def with_links(query: str) -> str:
    """The invoices of `query`, each with the number it replaces and the one that replaced it."""
    return f"""
        SELECT page.*, old.invoice_no AS replaces_no,
               new.id AS replaced_by_id, new.invoice_no AS replaced_by_no,
               (SELECT COALESCE(SUM(a.amount), 0) FROM tenant_data.invoice_advances a
                WHERE a.invoice_id = page.id AND a.status = 'held') AS advance_held
        FROM ({query}) page
        LEFT JOIN tenant_data.invoices old ON old.tenant_id = page.tenant_id AND old.id = page.replaces_id
        LEFT JOIN tenant_data.invoices new ON new.tenant_id = page.tenant_id AND new.replaces_id = page.id
    """


async def _read_invoice(conn, id: UUID) -> InvoiceOut:
    row = await conn.fetchrow(with_links("SELECT * FROM tenant_data.invoices WHERE id = $1"), id)
    lines = await conn.fetch("SELECT * FROM tenant_data.invoice_lines WHERE invoice_id = $1", id)
    return _row_to_out(row, lines)


def _row_to_out(invoice_row: asyncpg.Record, line_rows: list[asyncpg.Record] = None) -> InvoiceOut:
    d = dict(invoice_row)
    # Ensure decimals are correctly typed
    for key in ["subtotal", "discount", "total_vat", "rounding", "total_amount", "amount_paid", "balance_due"]:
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
