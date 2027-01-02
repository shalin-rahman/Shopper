"""The receipt of a sale: text for a receipt printer, and an A4 PDF."""

from __future__ import annotations

import io
import textwrap
from datetime import datetime
from decimal import Decimal
from typing import Any, NamedTuple
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, Response
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Spacer, Table, TableStyle
from starlette.concurrency import run_in_threadpool

from core.clock import SHOP_TZ, warranty_until
from core.dependencies import BranchDep, StaffDep
from core.tenant_context import TenantCtxDep
from services.buyer import buyer_on_paper, number_line, refuse_opening
from services.packs import PAPER_LINES, paper_price, paper_qty
from services.shop_print import (
    at_branch,
    draw_logo,
    footer_text,
    header_63,
    header_lines,
    payment_lines,
    receipt_is_63,
    shop_name,
)
from services.statement_pdf import _Paper

router = APIRouter(prefix="/v1/tenant/receipts", tags=["pos"])

COLS = 42  # characters on 80 mm paper


class Sale(NamedTuple):
    invoice: Any
    buyer: dict
    lines: list
    shop: Any
    subdomain: str
    cashier: str | None
    registered: Any = None  # the settings before the branch's address and phone replace them
    branch: Any = None


async def _read_sale(ctx, invoice_id: UUID, branch_choice) -> Sale:
    async with ctx.transaction() as conn:
        invoice = await conn.fetchrow("SELECT * FROM tenant_data.invoices WHERE id = $1", invoice_id)
        if not invoice:
            raise HTTPException(status_code=404, detail="Invoice not found")
        if invoice["branch_id"]:
            await branch_choice.check_access(conn, invoice["branch_id"])
        refuse_opening(invoice)
        seller = await conn.fetchrow(
            "SELECT full_name FROM tenant_data.staff WHERE id = $1", invoice.get("created_by")
        )
        settings = await conn.fetchrow("SELECT * FROM platform.tenant_settings WHERE tenant_id = $1", ctx.tenant_id)
        branch = await conn.fetchrow("SELECT * FROM tenant_data.branches WHERE id = $1", invoice.get("branch_id"))
        return Sale(
            invoice,
            await buyer_on_paper(conn, invoice),
            await conn.fetch(PAPER_LINES, invoice_id),
            at_branch(settings, branch),
            ctx.subdomain or "",
            seller["full_name"] if seller else None,
            dict(settings or {}),
            branch,
        )


def _in_language(row, key: str, bn: bool) -> str:
    return (row.get(f"{key}_bn") if bn else None) or row.get(f"{key}_en") or row.get(f"{key}_bn") or ""


def challan_content(sale: Sale, bn: bool) -> tuple[list[str], list[list[str]]]:
    """What the delivery challan says: the lines under the shop's header, and the table. Never an amount."""
    invoice, buyer = sale.invoice, sale.buyer
    head = [
        f"{'চালান নং' if bn else 'Invoice'}: {invoice['invoice_no']}",
        f"{'তারিখ' if bn else 'Date'}: {_sold_at(invoice)}",
    ]
    for label_en, label_bn, value in (
        ("Customer", "গ্রাহক", _in_language(buyer, "buyer_name", bn)),
        ("Phone", "ফোন", buyer.get("phone")),
        ("Delivery address", "পৌঁছানোর ঠিকানা", invoice.get("delivery_address")),
        ("Delivered by", "পৌঁছে দিচ্ছেন", invoice.get("delivered_by")),
    ):
        if value:
            head.append(f"{label_bn if bn else label_en}: {value}")
    rows = [["ক্রম", "বিবরণ", "পরিমাণ"] if bn else ["No", "Item", "Quantity"]]
    for number, line in enumerate(sale.lines, 1):
        qty = paper_qty(line, bn)
        if not line.get("pack_id") and line.get("unit"):
            qty = f"{qty} {line['unit']}"
        rows.append([str(number), _in_language(line, "name", bn) or str(line["description"]), qty])
    return head, rows


def challan_pdf(sale: Sale, bn: bool) -> bytes:
    paper = _Paper(bn)
    bn, write = paper.bn, paper.write
    shop = sale.shop
    head, rows = challan_content(sale, bn)

    story = [write(shop_name(shop, bn, sale.subdomain), 14, bold=True, align=TA_CENTER)]
    registered = shop if sale.registered is None else sale.registered
    header = header_63(registered, sale.branch, bn)
    story += [write(line, 8.5, align=TA_CENTER) for line in header if line]
    story += [Spacer(0, 3 * mm), write("ডেলিভারি চালান" if bn else "Delivery Challan", 13, bold=True,
                                       align=TA_CENTER, space=2 * mm)]
    story += [write(text) for text in head]
    story.append(Spacer(0, 3 * mm))
    story.append(Table(
        [[write(cell, bold=not n) for cell in row] for n, row in enumerate(rows)],
        colWidths=[14 * mm, 116 * mm, 50 * mm], repeatRows=1, style=TableStyle([
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#c9ced6")),
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eef1f4")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ])))
    story.append(Spacer(0, 22 * mm))
    signed = ("প্রদানকারীর স্বাক্ষর", "গ্রহীতার স্বাক্ষর") if bn else ("Delivered by (signature)", "Received by (signature)")
    story.append(Table(
        [[write(signed[0], align=TA_CENTER), "", write(signed[1], align=TA_CENTER)]],
        colWidths=[65 * mm, 50 * mm, 65 * mm], style=TableStyle([
            ("LINEABOVE", (0, 0), (0, 0), 0.8, colors.black), ("LINEABOVE", (2, 0), (2, 0), 0.8, colors.black),
        ])))

    output = io.BytesIO()
    SimpleDocTemplate(
        output, pagesize=A4, title=f"Challan {sale.invoice['invoice_no']}", leftMargin=15 * mm, rightMargin=15 * mm,
        topMargin=14 * mm, bottomMargin=16 * mm,
    ).build(story, onFirstPage=lambda canvas, _doc: draw_logo(
        canvas, shop, 15 * mm, A4[1] - 33 * mm, 25 * mm, 18 * mm))
    return output.getvalue()


def _sold_at(invoice) -> str:
    return invoice["created_at"].astimezone(SHOP_TZ).strftime("%Y-%m-%d %H:%M")


def warranty_row(line, sold_at: datetime, bn: bool) -> str | None:
    """The months sold with the line and the last day they cover, counted from the day of the sale."""
    months = line.get("warranty_months")
    if not months:
        return None
    last = warranty_until(sold_at, months)
    if bn:
        return f"ওয়ারেন্টি: {months} মাস, {last} পর্যন্ত"
    return f"Warranty: {months} month{'' if months == 1 else 's'}, until {last}"


def serials_row(line, bn: bool) -> str | None:
    """The numbers sold with the line, or None."""
    if not line.get("serials"):
        return None
    return ("সিরিয়াল: " if bn else "S/N: ") + ", ".join(line["serials"])


def _item_rows(name: str, qty: str, price: str, amount: str) -> list[str]:
    """One item: on one row when it fits, else with its name, and then its quantity, on a row of their own."""
    figures = f"{qty:>7} {price:>9} {amount:>9}"
    if len(name) <= 14 and len(figures) == 27:
        return [f"{name:<14} {figures}"]
    figures = f"{qty} {price:>9} {amount:>9}"
    if len(figures) <= COLS:
        return [name, figures.rjust(COLS)]
    return [name, qty.rjust(20), f"{price} {amount}".rjust(COLS)]


# Above this value a Mushak 6.3 must name the buyer, with address and BIN (s. 51).
BUYER_PARTICULARS_OVER = Decimal(25000)


def _is_63(sale: Sale, bn: bool) -> bool:
    """Whether this 80 mm receipt carries everything a Mushak 6.3 must; else it is a plain receipt."""
    if not receipt_is_63(sale.registered, sale.branch):
        return False
    if sale.invoice["total_amount"] <= BUYER_PARTICULARS_OVER:
        return True
    buyer = sale.buyer
    return all((_in_language(buyer, "buyer_name", bn), _in_language(buyer, "buyer_address", bn), buyer.get("buyer_bin")))


def _vat_rows(line) -> list[str]:
    """Under a line of a 6.3: the value without VAT, the rate, the VAT, and their sum at the right."""
    value = line["line_total"] - line["vat_amount"] - (line.get("discount_share") or 0)
    left = f"  VAT {line.get('vat_rate_pct', Decimal(0)).normalize():f}% on {value:.2f}: {line['vat_amount']:.2f}"
    total = f"{value + line['vat_amount']:.2f}"
    if len(left) + len(total) < COLS:
        return [left + total.rjust(COLS - len(left))]
    return [left, total.rjust(COLS)]


def receipt_text(sale: Sale, bn: bool) -> str:
    invoice, buyer, shop = sale.invoice, sale.buyer, sale.shop
    rule = "-" * COLS
    rows = [shop_name(shop, bn, sale.subdomain).center(COLS)]
    mushak = _is_63(sale, bn)
    header = header_63(sale.registered, sale.branch, bn) if mushak else header_lines(shop, bn)
    # An address is often wider than the paper.
    rows += [part.center(COLS) for line in header for part in textwrap.wrap(line, COLS)]
    title = ("মূসক ৬.৩" if bn else "Mushak 6.3") if mushak else ("রসিদ" if bn else "Receipt")
    rows += [title.center(COLS), rule]

    rows.append(f"{'চালান নং' if bn else 'Inv'}: {invoice['invoice_no']}")
    rows.append(f"{'তারিখ' if bn else 'Date'}: {_sold_at(invoice)}")
    if sale.cashier:
        rows.append(f"{'ক্যাশিয়ার' if bn else 'Cashier'}: {sale.cashier}")
    if customer := _in_language(buyer, "buyer_name", bn):
        rows.append(f"{'গ্রাহক' if bn else 'Cust'}: {customer}")
    if mushak and (address := _in_language(buyer, "buyer_address", bn)):
        rows += textwrap.wrap(f"{'ঠিকানা' if bn else 'Address'}: {address}", COLS)
    if number_line(buyer):
        rows.append(number_line(buyer, bn))
    rows.append(rule)

    rows += _item_rows(*(("বিবরণ", "পরিমাণ", "মূল্য", "মোট") if bn else ("Item", "Qty", "Price", "Total")))
    rows.append(rule)
    for line in sale.lines:
        # VAT has its own row below, so quantity times price is the amount of the line.
        rows += _item_rows(
            _in_language(line, "name", bn) or str(line["description"]), paper_qty(line, bn),
            f"{paper_price(line):.2f}", f"{line['line_total'] - line['vat_amount']:.2f}",
        )
        if mushak:
            rows += _vat_rows(line)
        if warranty := warranty_row(line, invoice.get("issued_at") or invoice["created_at"], bn):
            rows.append(f"  {warranty}")
        if numbers := serials_row(line, bn):
            rows += textwrap.wrap(numbers, COLS, initial_indent="  ", subsequent_indent="  ")
    rows.append(rule)

    def total(label_en: str, label_bn: str, value) -> None:
        rows.append(f"{(label_bn if bn else label_en) + ':':<25} {value:>16.2f}")

    total("SUBTOTAL", "সাবটোটাল", invoice["subtotal"])
    if invoice["discount"]:
        total("DISCOUNT", "ছাড়", -invoice["discount"])
    if (after := _value_after_discount(sale)) is not None:
        total("AFTER DISCOUNT", "ছাড়ের পর", after)
    total("TOTAL VAT", "মোট মূসক", invoice["total_vat"])
    if invoice.get("rounding"):
        total("ROUNDING", "রাউন্ডিং", invoice["rounding"])
    total("TOTAL", "সর্বমোট", invoice["total_amount"])
    rows.append(rule)
    total("PAID", "পরিশোধিত", invoice["amount_paid"])
    total("DUE", "বকেয়া", invoice["balance_due"])
    rows.append(rule)

    if wallets := payment_lines(shop, bn):
        rows += [*wallets, rule]
    footer = footer_text(shop, bn) or ("কেনাকাটার জন্য ধন্যবাদ!" if bn else "Thank you for shopping!")
    rows += [footer.center(COLS), rule, "\n\n\n"]
    return "\n".join(rows)


def _value_after_discount(sale: Sale) -> Decimal | None:
    """The value VAT was worked out on (D44); None when there is no discount or VAT was on the full value."""
    invoice = sale.invoice
    if not invoice["discount"] or any(line.get("discount_share") is None for line in sale.lines):
        return None
    return invoice["subtotal"] - invoice["discount"]


def receipt_pdf(sale: Sale, bn: bool) -> bytes:
    paper = _Paper(bn)
    bn, write, money = paper.bn, paper.write, paper.money
    invoice, buyer, shop = sale.invoice, sale.buyer, sale.shop

    story = [write(shop_name(shop, bn, sale.subdomain), 14, bold=True, align=TA_CENTER)]
    # Like the Mushak download: the registered address, and the branch on a line of its own.
    registered = shop if sale.registered is None else sale.registered
    header = header_63(registered, sale.branch, bn)
    story += [write(line, 8.5, align=TA_CENTER) for line in header if line]
    # Only a VAT-registered shop's paper is the Mushak form.
    if shop.get("vat_registered"):
        title = "মূসক ৬.৩ - কর চালান" if bn else "Mushak 6.3 - Tax Invoice"
    else:
        title = "চালান" if bn else "Invoice"
    story += [Spacer(0, 3 * mm), write(title, 13, bold=True, align=TA_CENTER, space=2 * mm)]

    sold = [
        f"{'চালান নং' if bn else 'Invoice No'}: {invoice['invoice_no']}",
        f"{'তারিখ' if bn else 'Date'}: {paper.digits(_sold_at(invoice))}",
    ]
    if sale.cashier:
        sold.append(f"{'ক্যাশিয়ার' if bn else 'Cashier'}: {sale.cashier}")
    customer = _in_language(buyer, "buyer_name", bn) or ("নগদ" if bn else "Cash")
    bought = [f"{'গ্রাহক' if bn else 'Customer'}: {customer}"]
    if buyer["phone"]:
        bought.append(f"{'ফোন' if bn else 'Phone'}: {paper.digits(buyer['phone'])}")
    if address := _in_language(buyer, "buyer_address", bn):
        bought.append(f"{'ঠিকানা' if bn else 'Address'}: {address}")
    if number := number_line(buyer, bn):
        bought.append(number)
    top = ("VALIGN", (0, 0), (-1, -1), "TOP")
    story += [
        Table([[[write(text) for text in sold], [write(text) for text in bought]]], colWidths=[90 * mm] * 2,
              style=TableStyle([top, ("LEFTPADDING", (0, 0), (-1, -1), 3)])),
        Spacer(0, 3 * mm),
    ]

    def right(text: str, size: float = 9, bold: bool = False):
        return write(text, size, bold=bold, align=TA_RIGHT)

    names = ("পণ্য / SKU", "পরিমাণ", "মূল্য", "মূসক", "মোট") if bn else ("Item / SKU", "Qty", "Price", "VAT", "Total")
    rows = [[write(names[0], bold=True), *(right(name, bold=True) for name in names[1:])]]
    for line in sale.lines:
        name = _in_language(line, "name", bn) or str(line["description"])
        cell = [write(f"{name} ({line['sku']})" if line["sku"] else name)]
        if warranty := warranty_row(line, invoice.get("issued_at") or invoice["created_at"], bn):
            cell.append(write(paper.digits(warranty), 7.5))
        if numbers := serials_row(line, bn):
            cell.append(write(numbers, 7.5))
        rows.append([
            cell, right(paper.digits(paper_qty(line, bn))),
            right(money(paper_price(line))), right(money(line["vat_amount"])), right(money(line["line_total"])),
        ])
    story += [
        Table(rows, colWidths=[72 * mm, 32 * mm, 26 * mm, 22 * mm, 28 * mm], repeatRows=1, style=TableStyle([
            top, ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eef1f4")),
            ("LINEBELOW", (0, 0), (-1, -1), 0.3, colors.HexColor("#c9ced6")),
            ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3),
        ])),
        Spacer(0, 3 * mm),
    ]

    totals = [
        ("Subtotal", "সাবটোটাল", invoice["subtotal"]),
        ("Discount", "ছাড়", -invoice["discount"]),
        ("Value after discount", "ছাড়ের পর মূল্য", _value_after_discount(sale)),
        ("Total VAT", "মোট মূসক", invoice["total_vat"]),
        ("Rounding", "রাউন্ডিং", invoice.get("rounding")),
        ("GRAND TOTAL", "সর্বমোট", invoice["total_amount"]),
        ("Paid", "পরিশোধিত", invoice["amount_paid"]),
        ("Due", "বকেয়া", invoice["balance_due"]),
    ]
    rows = []
    for label_en, label_bn, value in totals:
        if value is None or (not value and label_en in ("Discount", "Rounding")):
            continue
        big = {"size": 12, "bold": True} if label_en == "GRAND TOTAL" else {}
        rows.append([write(label_bn if bn else label_en, **big), right(money(value), **big)])
    story.append(Table(rows, colWidths=[45 * mm, 40 * mm], hAlign="RIGHT", style=TableStyle([
        top, ("TOPPADDING", (0, 0), (-1, -1), 1), ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
        ("RIGHTPADDING", (0, 0), (-1, -1), 3),
    ])))

    story.append(Spacer(0, 5 * mm))
    if terms := invoice.get("terms"):
        story.append(write(f"{'শর্তাবলি' if bn else 'Terms'}: {terms}", space=2 * mm))
    story += [write(text) for text in [*payment_lines(shop, bn), footer_text(shop, bn)] if text]

    output = io.BytesIO()
    SimpleDocTemplate(
        output, pagesize=A4, title=f"Invoice {invoice['invoice_no']}", leftMargin=15 * mm, rightMargin=15 * mm,
        topMargin=14 * mm, bottomMargin=16 * mm,
    ).build(story, onFirstPage=lambda canvas, _doc: draw_logo(
        canvas, shop, 15 * mm, A4[1] - 33 * mm, 25 * mm, 18 * mm))
    return output.getvalue()


@router.get("/{invoice_id}")
async def get_thermal_receipt(
    ctx: TenantCtxDep,
    invoice_id: UUID,
    _auth: StaffDep,
    branch: BranchDep,
    lang: str = Query("en", pattern="^(en|bn)$")
):
    """
    Generates a bilingual receipt for thermal printers (80mm).
    """
    sale = await _read_sale(ctx, invoice_id, branch)
    return Response(content=receipt_text(sale, lang == "bn"), media_type="text/plain; charset=utf-8")


@router.get("/{invoice_id}/pdf", responses={200: {"content": {"application/pdf": {}}}})
async def get_pdf_receipt(
    ctx: TenantCtxDep,
    invoice_id: UUID,
    _auth: StaffDep,
    branch: BranchDep,
    lang: str = Query("en", pattern="^(en|bn)$")
):
    """
    Generates the A4 invoice; for a VAT-registered shop it is the Mushak 6.3.
    """
    sale = await _read_sale(ctx, invoice_id, branch)
    return Response(content=await run_in_threadpool(receipt_pdf, sale, lang == "bn"), media_type="application/pdf")


@router.get("/{invoice_id}/challan")
async def get_challan(
    ctx: TenantCtxDep,
    invoice_id: UUID,
    _auth: StaffDep,
    branch: BranchDep,
    lang: str = Query("en", pattern="^(en|bn)$")
):
    """The delivery paper of an issued sale: what goes where, with no prices. It moves no stock."""
    sale = await _read_sale(ctx, invoice_id, branch)
    if sale.invoice["status"] in ("draft", "cancelled"):
        raise HTTPException(status_code=409, detail="A challan is for an issued invoice")
    return Response(
        content=await run_in_threadpool(challan_pdf, sale, lang == "bn"), media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="challan_{invoice_id}.pdf"'},
    )
