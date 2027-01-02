"""The printed quotation: the shop's header, the lines as quoted, and that it is not a VAT invoice."""
from __future__ import annotations

import io

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Spacer, Table, TableStyle

from core.clock import SHOP_TZ
from schemas.quotation import QuotationOut
from services.packs import paper_qty
from services.shop_print import draw_logo, footer_text, header_lines, payment_lines, shop_name
from services.statement_pdf import _Paper


def quotation_content(quotation: QuotationOut, paper: _Paper) -> tuple[list[str], list[list[str]], list[list[str]]]:
    """The lines under the header, the table of goods and the sums."""
    bn, money = paper.bn, paper.money
    head = [
        f"{'দরপত্র নং' if bn else 'Quotation'}: {quotation.quotation_no}",
        f"{'তারিখ' if bn else 'Date'}: {paper.day(quotation.created_at.astimezone(SHOP_TZ).date())}",
        f"{'মেয়াদ' if bn else 'Valid until'}: {paper.day(quotation.valid_until)}",
    ]
    customer = (quotation.customer_name_bn if bn else None) or quotation.customer_name_en
    if customer:
        head.append(f"{'গ্রাহক' if bn else 'Customer'}: {customer}")
    if quotation.customer_phone:
        head.append(f"{'ফোন' if bn else 'Phone'}: {quotation.customer_phone}")

    rows = [["ক্রম", "বিবরণ", "পরিমাণ", "দর", "ভ্যাট %", "টাকা"] if bn
            else ["No", "Item", "Quantity", "Price", "VAT %", "Amount"]]
    for number, line in enumerate(quotation.lines, 1):
        qty = paper_qty(line.model_dump(), bn)
        if not line.pack_id and line.unit:
            qty = f"{qty} {line.unit}"
        name = (line.name_bn if bn else None) or line.name_en or line.description or ""
        rows.append([
            paper.digits(str(number)), name, qty, money(line.price),
            paper.digits(f"{line.vat_rate_pct.normalize():f}"), money(line.amount),
        ])

    sums = [["মোট" if bn else "Subtotal", money(quotation.subtotal)]]
    if quotation.discount:
        sums.append(["ছাড়" if bn else "Discount", money(-quotation.discount)])
    if not quotation.prices_include_vat:
        sums.append(["ভ্যাট" if bn else "VAT", money(quotation.total_vat)])
    if quotation.rounding:
        sums.append(["রাউন্ডিং" if bn else "Rounding", money(quotation.rounding)])
    sums.append(["সর্বমোট" if bn else "Total", money(quotation.total_amount, unit=True)])
    if quotation.prices_include_vat and quotation.total_vat:
        sums.append(["এর মধ্যে ভ্যাট" if bn else "VAT included", money(quotation.total_vat)])
    return head, rows, sums


def quotation_pdf(quotation: QuotationOut, shop: dict, subdomain: str, bn: bool) -> bytes:
    paper = _Paper(bn)
    bn, write = paper.bn, paper.write
    head, rows, sums = quotation_content(quotation, paper)

    story = [write(shop_name(shop, bn, subdomain), 14, bold=True, align=TA_CENTER)]
    story += [write(line, 8.5, align=TA_CENTER) for line in header_lines(shop, bn) if line]
    story += [
        Spacer(0, 3 * mm),
        write("দরপত্র" if bn else "Quotation", 13, bold=True, align=TA_CENTER),
        write("এটি ভ্যাট চালান নয়" if bn else "This is not a VAT invoice", 8.5, align=TA_CENTER, space=2 * mm),
    ]
    story += [write(text) for text in head]
    story.append(Spacer(0, 3 * mm))
    story.append(Table(
        [[write(cell, bold=not n, align=TA_RIGHT if column > 2 else 0) for column, cell in enumerate(row)]
         for n, row in enumerate(rows)],
        colWidths=[12 * mm, 68 * mm, 32 * mm, 25 * mm, 15 * mm, 28 * mm], repeatRows=1, style=TableStyle([
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#c9ced6")),
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eef1f4")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ])))
    story.append(Spacer(0, 2 * mm))
    story.append(Table(
        [[write(label, align=TA_RIGHT), write(value, align=TA_RIGHT)] for label, value in sums],
        colWidths=[140 * mm, 40 * mm]))
    if quotation.terms:
        story.append(Spacer(0, 3 * mm))
        story.append(write("শর্তাবলি" if bn else "Terms", bold=True))
        story += [write(line, 8.5) for line in quotation.terms.splitlines() if line.strip()]
    story.append(Spacer(0, 3 * mm))
    story += [write(line, 8.5) for line in payment_lines(shop, bn)]
    footer = footer_text(shop, bn)
    if footer:
        story += [Spacer(0, 3 * mm), write(footer, 8.5, align=TA_CENTER)]

    output = io.BytesIO()
    SimpleDocTemplate(
        output, pagesize=A4, title=f"Quotation {quotation.quotation_no}", leftMargin=15 * mm, rightMargin=15 * mm,
        topMargin=14 * mm, bottomMargin=16 * mm,
    ).build(story, onFirstPage=lambda canvas, _doc: draw_logo(
        canvas, shop, 15 * mm, A4[1] - 33 * mm, 25 * mm, 18 * mm))
    return output.getvalue()
