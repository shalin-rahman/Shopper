"""Mushak 6.6, the certificate of VAT deducted at source.

The wording is that of the form in the VAT and SD Rules 2016, rule 40(1)(f). A later order may
have changed it: the shop's VAT consultant confirms the form before it is used (V3).
"""
from __future__ import annotations

import io
from typing import Any

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Spacer, Table, TableStyle

from schemas.vat_deduction import VatDeductionOut
from services.shop_print import shop_name
from services.statement_pdf import _Paper

_HEAD = ("গণপ্রজাতন্ত্রী বাংলাদেশ সরকার", "জাতীয় রাজস্ব বোর্ড", "উৎসে কর কর্তন সনদপত্র")
_RULE = "[বিধি ৪০ এর উপ-বিধি (১) এর দফা (চ) দ্রষ্টব্য]"
_TEXT = (
    "এই মর্মে প্রত্যয়ন করা যাইতেছে যে, আইনের ধারা ৪৯ অনুযায়ী উৎসে কর কর্তনযোগ্য সরবরাহ হইতে প্রযোজ্য "
    "মূল্য সংযোজন কর বাবদ উৎসে কর কর্তন করা হইল। কর্তনকৃত মূল্য সংযোজন করের অর্থ বুক ট্রান্সফার/ট্রেজারি "
    "চালান/দাখিলপত্রে বৃদ্ধিকারী সমন্বয়ের মাধ্যমে সরকারি কোষাগারে জমা প্রদান করা হইয়াছে। কপি এতদসংগে "
    "সংযুক্ত করা হইল (প্রযোজ্য ক্ষেত্রে)।"
)
_DEPOSIT = {
    "return_adjustment": "দাখিলপত্রে বৃদ্ধিকারী সমন্বয়",
    "treasury_challan": "ট্রেজারি চালান",
    "book_transfer": "বুক ট্রান্সফার",
}
_COLUMNS = (
    "ক্রমিক নং", "সরবরাহকারীর নাম", "সরবরাহকারীর বিআইএন", "কর চালানপত্র নম্বর", "ইস্যুর তারিখ",
    "মোট সরবরাহ মূল্য* (টাকা)", "মূসকের পরিমাণ (টাকা)", "উৎসে কর্তনকৃত মূসকের পরিমাণ (টাকা)",
)
_NOTE = "* মূসক ও সম্পূরক শুল্ক (যদি থাকে) সহ মূল্য।"


def mushak66_content(deduction: VatDeductionOut, shop: Any, fallback: str, paper: _Paper) -> tuple[list[str], list[list[str]], str]:
    """The lines about the shop, the table, and how the VAT was paid in."""
    shop = dict(shop or {})
    head = [
        f"উৎসে কর কর্তনকারী সত্তার নাম: {shop_name(shop, True, fallback)}",
        f"উৎসে কর কর্তনকারী সত্তার ঠিকানা: {shop.get('address_bn') or shop.get('address_en') or ''}",
        f"উৎসে কর কর্তনকারী সত্তার বিআইএন (প্রযোজ্য ক্ষেত্রে): {shop.get('bin') or ''}",
        f"উৎসে কর কর্তন সনদপত্র নং: {deduction.certificate_no}",
        f"জারির তারিখ: {paper.day(deduction.issued_on)}",
    ]
    supplier = deduction.supplier_name_bn or deduction.supplier_name_en or ""
    rows = [list(_COLUMNS)]
    for number, line in enumerate(deduction.lines, 1):
        rows.append([
            paper.digits(str(number)), supplier, deduction.supplier_bin, line.invoice_no, paper.day(line.invoice_date),
            paper.money(line.value), paper.money(line.vat), paper.money(line.deducted),
        ])
    rows.append([
        "", "মোট", "", "", "", paper.money(deduction.total_value), paper.money(deduction.total_vat),
        paper.money(deduction.total_deducted),
    ])
    deposit = f"জমার মাধ্যম: {_DEPOSIT[deduction.deposit_method]}"
    if deduction.deposit_ref:
        deposit += f", নম্বর {deduction.deposit_ref}"
    return head, rows, f"{deposit}, তারিখ {paper.day(deduction.deposited_on)}"


# Millimetres, the full width of the page. The value column holds a total in crores on one line.
_WIDTHS = (10, 30, 26, 25, 20, 26, 21, 22)


def mushak66_pdf(deduction: VatDeductionOut, shop: Any, fallback: str) -> bytes:
    paper = _Paper(True)
    write = paper.write
    head, rows, deposit = mushak66_content(deduction, shop, fallback, paper)

    story = [write("মূসক-৬.৬", 11, bold=True, align=TA_RIGHT)]
    story += [write(line, 11, bold=n == 2, align=TA_CENTER) for n, line in enumerate(_HEAD)]
    story.append(write(_RULE, 9, align=TA_CENTER, space=4 * mm))
    if deduction.cancelled:
        story.append(write("বাতিল", 18, bold=True, align=TA_CENTER, space=4 * mm))
    story += [write(line, 10) for line in head]
    story += [Spacer(0, 4 * mm), write(_TEXT, 10), Spacer(0, 4 * mm)]
    last = len(rows) - 1
    story.append(Table(
        [[write(cell, 8, bold=n in (0, last), align=TA_RIGHT if n and column > 4 else 0)
          for column, cell in enumerate(row)] for n, row in enumerate(rows)],
        colWidths=[width * mm for width in _WIDTHS], repeatRows=1,
        style=TableStyle([
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#c9ced6")),
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eef1f4")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3),
        ]),
    ))
    story += [Spacer(0, 2 * mm), write(_NOTE, 8), Spacer(0, 3 * mm), write(deposit, 10), Spacer(0, 14 * mm)]
    story += [write(line, 10) for line in ("ক্ষমতাপ্রাপ্ত কর্মকর্তার-", "স্বাক্ষর:", "নাম:")]

    output = io.BytesIO()
    SimpleDocTemplate(
        output, pagesize=A4, title=f"Mushak 6.6 {deduction.certificate_no}", leftMargin=15 * mm, rightMargin=15 * mm,
        topMargin=14 * mm, bottomMargin=16 * mm,
    ).build(story)
    return output.getvalue()
