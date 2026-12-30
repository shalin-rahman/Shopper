"""Every report as an Excel or a PDF file: the shop, the title, the period, who printed it and the totals.

Working papers, not official Mushak forms.
"""
from __future__ import annotations

import io
from datetime import date
from decimal import Decimal
from typing import Literal

import openpyxl
from fastapi import HTTPException, Response
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A3, A4, landscape
from reportlab.lib.units import mm
from reportlab.platypus import LongTable, SimpleDocTemplate, Spacer, TableStyle
from starlette.concurrency import run_in_threadpool

from core.clock import shop_now
from services.shop_print import draw_logo, header_lines
from services.statement_pdf import _Paper

FileFormat = Literal["json", "xlsx", "pdf"]
Lang = Literal["en", "bn"]
MAX_FILE_ROWS = 20_000
_XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

# The titles, column names and fixed row names of the reports. Data is printed as it is.
_BN = {
    "Sales by day": "দিনভিত্তিক বিক্রয়", "Sales by product": "পণ্যভিত্তিক বিক্রয়",
    "Sales by category": "ক্যাটাগরিভিত্তিক বিক্রয়", "Sales by brand": "ব্র্যান্ডভিত্তিক বিক্রয়",
    "Sales by cashier": "ক্যাশিয়ারভিত্তিক বিক্রয়", "Sales by salesperson": "বিক্রয়কর্মীভিত্তিক বিক্রয়",
    "Sales by branch": "শাখাভিত্তিক বিক্রয়", "Sales by method": "পরিশোধ পদ্ধতিভিত্তিক বিক্রয়",
    "Dues by age": "বয়সভিত্তিক বাকি", "Stock by age": "বয়সভিত্তিক মজুদ", "Stock value": "মজুদের মূল্য",
    "VAT register": "ভ্যাট রেজিস্টার", "Mushak 6.10": "মূসক ৬.১০", "Mushak 6.1": "মূসক ৬.১",
    "Mushak 6.2.1": "মূসক ৬.২.১", "Serial": "ক্রমিক", "Opening qty": "প্রারম্ভিক পরিমাণ",
    "Opening value": "প্রারম্ভিক মূল্য", "Purchase qty": "ক্রয় পরিমাণ", "Purchase value": "ক্রয় মূল্য",
    "Total qty": "মোট পরিমাণ", "Total value": "মোট মূল্য", "Seller Name": "বিক্রেতার নাম",
    "Seller address": "বিক্রেতার ঠিকানা", "Seller BIN / NID": "বিক্রেতার বিআইএন / এনআইডি",
    "Purchase invoice no": "ক্রয় চালান নং", "Purchase date": "ক্রয়ের তারিখ", "Goods sold": "বিক্রীত পণ্যের বিবরণ",
    "Sold qty": "বিক্রীত পরিমাণ", "Supplementary duty": "সম্পূরক শুল্ক", "Buyer address": "ক্রেতার ঠিকানা",
    "Buyer BIN / NID": "ক্রেতার বিআইএন / এনআইডি", "Sales invoice no": "বিক্রয় চালান নং",
    "Sales date": "বিক্রয়ের তারিখ", "Closing qty": "সমাপনী পরিমাণ",
    "Closing value at cost": "সমাপনী মূল্য (ক্রয়মূল্যে)", "Remarks": "মন্তব্য",
    "Purchase return": "ক্রয় ফেরত", "Sales return": "বিক্রয় ফেরত", "Cancelled sale": "বাতিল বিক্রয়",
    "Stock count": "মজুদ গণনা", "Opening stock": "প্রারম্ভিক মজুদ", "Adjustment": "সমন্বয়",
    "damage": "নষ্ট",
    "Business analytics": "ব্যবসা বিশ্লেষণ", "Trial balance": "রেওয়ামিল", "Profit and loss": "লাভ-ক্ষতি",
    "Balance sheet": "উদ্বৃত্তপত্র", "Ledger": "খতিয়ান", "Purchases": "ক্রয়", "Expenses": "খরচ",
    "Stock movements": "মজুদের ওঠানামা", "Stock losses": "মজুদের ক্ষতি", "Collections": "আদায় ও পরিশোধ",
    "Account": "হিসাব", "Address": "ঠিকানা", "After discount": "ছাড়ের পর", "Amount": "টাকার অঙ্ক",
    "Balance": "ব্যালেন্স", "Branch": "শাখা", "Brand": "ব্র্যান্ড", "Buyer Name": "ক্রেতার নাম",
    "Cashier": "ক্যাশিয়ার", "Category": "ক্যাটাগরি", "Closing": "সমাপনী", "Closing credit": "সমাপনী ক্রেডিট",
    "Closing debit": "সমাপনী ডেবিট", "Code": "কোড", "Collected": "আদায়", "Cost": "ক্রয়মূল্য",
    "Credit": "ক্রেডিট", "Customer": "ক্রেতা", "Date": "তারিখ", "Days since last sale": "শেষ বিক্রির পর দিন",
    "Debit": "ডেবিট", "Description": "বিবরণ", "Discount": "ছাড়", "EOQ": "অর্থনৈতিক ফরমাশ পরিমাণ",
    "In": "জমা/আগমন", "Invoice No": "ইনভয়েস নং", "Item": "খাত", "Method": "পদ্ধতি", "Net": "নিট",
    "Net sales": "নিট বিক্রয়", "Sales before returns": "ফেরতের আগের বিক্রয়",
    "Sales after returns": "ফেরত বাদে বিক্রয়", "before returns": "ফেরতের আগে", "after returns": "ফেরত বাদে", "Number": "নম্বর", "Opening": "প্রারম্ভিক", "Over 90": "৯০-এর বেশি",
    "Opening (debit less credit)": "প্রারম্ভিক (ডেবিট বাদ ক্রেডিট)", "Out": "খরচ/নির্গমন", "Paid": "পরিশোধ",
    "Party": "পক্ষ", "Phone": "ফোন", "Product": "পণ্য", "Profit": "লাভ", "Quantity": "পরিমাণ",
    "Reason": "কারণ", "Received": "গ্রহণ", "Refunded": "ফেরত দেওয়া", "Returned": "ফেরত", "Returns": "ফেরত",
    "SKU": "এসকেইউ", "Sales": "বিক্রয় সংখ্যা", "Salesperson": "বিক্রয়কর্মী", "Sold": "বিক্রীত",
    "Staff": "কর্মী", "Still due": "বাকি", "Supplier": "সরবরাহকারী", "Taxable Value": "করযোগ্য মূল্য",
    "Total": "মোট", "Type": "ধরন", "Unit": "একক", "Unit cost": "একক ক্রয়মূল্য", "VAT": "ভ্যাট",
    "Value": "মূল্য", "BIN / NID / TIN": "বিআইএন / এনআইডি / টিআইএন", "Qty": "পরিমাণ",
    "Turnover ratio": "মজুদ আবর্তন অনুপাত", "Average stock value": "গড় মজুদ মূল্য",
    "Yearly cost of goods sold": "বার্ষিক বিক্রীত পণ্যের ব্যয়", "Sales, without VAT": "বিক্রয়, ভ্যাট ছাড়া",
    "Cost of goods sold": "বিক্রীত পণ্যের ব্যয়", "Gross profit": "মোট লাভ", "Net profit": "নিট লাভ",
    "Assets": "সম্পদ", "Liabilities": "দায়", "Equity": "মালিকানা", "Total assets": "মোট সম্পদ",
    "Total liabilities and equity": "মোট দায় ও মালিকানা", "Opening balance": "প্রারম্ভিক ব্যালেন্স",
    "Closing balance": "সমাপনী ব্যালেন্স", "Salary": "বেতন",
    "0-30 days": "০-৩০ দিন", "31-60 days": "৩১-৬০ দিন", "61-90 days": "৬১-৯০ দিন",
    "Over 90 days": "৯০ দিনের বেশি",
    "Period": "সময়কাল", "Printed": "মুদ্রণ", "By": "মুদ্রণকারী", "Page": "পৃষ্ঠা", "Shop": "দোকান",
    "Report": "প্রতিবেদন", "Other cost": "অন্যান্য খরচ", "Input VAT": "ক্রয়ের ভ্যাট",
    "VAT not entered": "ভ্যাট লেখা হয়নি",
}


def _translated(value, bn: bool):
    if not bn or not isinstance(value, str):
        return value
    # A title that says which sales it counts: "Sales by day (after returns)".
    for note in ("before returns", "after returns"):
        if value.endswith(f" ({note})"):
            base = value[: -len(note) - 3]
            return f"{_BN.get(base, base)} ({_BN[note]})"
    return _BN.get(value, value)


async def report_file(
    ctx, auth: dict, fmt: str, lang: str, *, title: str, name: str, headers: list[str], rows: list,
    period: tuple[date, ...] = (), qty: tuple[int, ...] = (),
) -> Response:
    """The file of one report. `rows` holds every row, the total rows at the end.

    `qty` numbers the columns that are quantities: a PDF writes those without trailing zeros.
    """
    if len(rows) > MAX_FILE_ROWS:
        raise HTTPException(422, f"A file holds up to {MAX_FILE_ROWS} rows. Ask for a shorter period.")
    async with ctx.transaction() as conn:
        settings = await conn.fetchrow("SELECT * FROM platform.tenant_settings WHERE tenant_id = $1", ctx.tenant_id)
        printer = await conn.fetchval("SELECT full_name FROM tenant_data.staff WHERE id = $1", auth["uid"])
    shop = dict(settings) if settings else {}
    make = _pdf if fmt == "pdf" else _excel
    data = await run_in_threadpool(
        make, shop, ctx.subdomain, lang == "bn", title, headers, rows, period, printer or "", qty,
    )
    return Response(
        data,
        media_type="application/pdf" if fmt == "pdf" else _XLSX,
        headers={"Content-Disposition": f"attachment; filename={name}.{fmt}"},
    )


def _shop_title(shop: dict, bn: bool, fallback: str) -> str:
    return (shop.get("legal_title_bn") if bn else None) or shop.get("legal_title_en") or fallback


def _excel(shop, fallback, bn, title, headers, rows, period, printer, qty) -> bytes:
    """The table alone on the first sheet; the shop and the rest on the printed page and a second sheet."""
    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.title = _translated(title, bn)[:31]

    def add(target, values):
        target.append([
            float(value) if isinstance(value, Decimal)
            else ILLEGAL_CHARACTERS_RE.sub("", value) if isinstance(value, str) else value
            for value in values
        ])
        for cell in target[target.max_row]:
            # A name such as "=HYPERLINK(...)" is text, never a formula.
            if isinstance(cell.value, str) and cell.value.startswith(("=", "+", "-", "@")):
                cell.data_type = "s"
                cell.quotePrefix = True

    add(sheet, [_translated(header, bn) for header in headers])
    for row in rows:
        add(sheet, [_translated(value, bn) for value in row])
    sheet.print_title_rows = "1:1"

    shop_title = _shop_title(shop, bn, fallback)
    covered = " - ".join(day.isoformat() for day in period)
    printed = shop_now().strftime("%d-%m-%Y %H:%M")
    head = [shop_title, *header_lines(shop, bn), _translated(title, bn), covered]
    foot = f"{_translated('Printed', bn)}: {printed} {printer}"
    # "&" starts a code in a page header, and Excel takes 255 characters.
    clean = lambda text: ILLEGAL_CHARACTERS_RE.sub("", text).replace("&", "&&")[:250]
    sheet.oddHeader.center.text = clean("\n".join(line for line in head if line))
    sheet.oddFooter.left.text = clean(foot)
    sheet.oddFooter.right.text = "&P / &N"

    info = workbook.create_sheet(_translated("Report", bn))
    for row in (
        [_translated("Shop", bn), shop_title], *[["", line] for line in header_lines(shop, bn)],
        [_translated("Report", bn), _translated(title, bn)], [_translated("Period", bn), covered],
        [_translated("Printed", bn), printed], [_translated("By", bn), printer],
    ):
        add(info, row)

    output = io.BytesIO()
    workbook.save(output)
    return output.getvalue()


def _pdf(shop, fallback, bn, title, headers, rows, period, printer, qty) -> bytes:
    paper = _Paper(bn)
    bn = paper.bn
    page = landscape(A3) if len(headers) > 16 else landscape(A4) if len(headers) > 6 else A4
    margin = 12 * mm
    width = page[0] - 2 * margin
    size = 7.5

    def text(value, column: int) -> str:
        if value is None:
            return ""
        if isinstance(value, Decimal):
            if column not in qty:
                return paper.money(value)
            number = f"{value:.3f}".rstrip("0").rstrip(".")
            return paper.digits(number)
        if isinstance(value, date):
            return paper.day(value)
        if isinstance(value, int):
            return paper.digits(str(value))
        return _translated(str(value), bn)

    numeric = [
        any(isinstance(row[i], (int, float, Decimal)) for row in rows[:200] + rows[-1:]) for i in range(len(headers))
    ]
    table = [[text(value, i) for i, value in enumerate(row)] for row in rows]
    heads = [_translated(header, bn) for header in headers]
    weights = [
        min(max([len(heads[i])] + [len(row[i]) for row in table[:500]]) + 2, 40) for i in range(len(headers))
    ]
    widths = [width * weight / sum(weights) for weight in weights]

    def cell(value: str, column: int, bold: bool = False):
        align = TA_RIGHT if numeric[column] else TA_LEFT
        return paper.write(value, size=size, bold=bold, align=align)

    cells = [[cell(value, i, True) for i, value in enumerate(heads)]]
    # A number fits on its line, so plain text does and is far faster to lay out.
    cells += [[value if numeric[i] and not bn else cell(value, i) for i, value in enumerate(row)] for row in table]
    body = LongTable(cells, colWidths=widths, repeatRows=1)
    body.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, -1), paper.fonts["latin"] if paper.fonts else "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), size),
        ("LEADING", (0, 0), (-1, -1), size * 1.5),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        *[("ALIGN", (i, 1), (i, -1), "RIGHT") for i, is_number in enumerate(numeric) if is_number],
        ("LINEBELOW", (0, 0), (-1, 0), 0.8, colors.black),
        ("LINEBELOW", (0, 1), (-1, -1), 0.25, colors.lightgrey),
    ]))

    shop_title = _shop_title(shop, bn, fallback)
    story = [paper.write(shop_title, 13, bold=True, align=TA_CENTER)]
    story += [paper.write(line, 8, align=TA_CENTER) for line in header_lines(shop, bn)]
    story += [Spacer(0, 2 * mm), paper.write(_translated(title, bn), 12, bold=True, align=TA_CENTER)]
    if period:
        covered = " - ".join(paper.day(day) for day in period)
        story.append(paper.write(f"{_translated('Period', bn)}: {covered}", 8.5, align=TA_CENTER))
    story += [Spacer(0, 3 * mm), body]

    printed = paper.digits(shop_now().strftime("%d-%m-%Y %H:%M"))

    def footer(canvas, doc):
        line = (f"{_translated('Printed', bn)}: {printed} {printer} | "
                f"{_translated('Page', bn)} {paper.digits(str(doc.page))}")
        written = paper.write(line, 7.5, align=TA_CENTER)
        written.wrapOn(canvas, width, margin)
        written.drawOn(canvas, margin, 5 * mm)

    def first(canvas, doc):
        draw_logo(canvas, shop, margin, page[1] - margin - 18 * mm, 30 * mm, 18 * mm)
        footer(canvas, doc)

    output = io.BytesIO()
    SimpleDocTemplate(
        output, pagesize=page, leftMargin=margin, rightMargin=margin, topMargin=margin, bottomMargin=margin,
        title=title,
    ).build(story, onFirstPage=first, onLaterPages=footer)
    return output.getvalue()
