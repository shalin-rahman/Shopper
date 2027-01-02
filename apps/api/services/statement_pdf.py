"""The statement of a customer or a supplier: the days and format of the answer, and the A4 paper."""

from __future__ import annotations

import io
import re
from datetime import date, datetime
from decimal import Decimal
from functools import cache
from itertools import groupby
from pathlib import Path
from typing import Annotated, Literal
from uuid import UUID
from xml.sax.saxutils import escape

from fastapi import Depends, HTTPException, Response
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from starlette.concurrency import run_in_threadpool

from core.clock import shop_now
from schemas.party import StatementOut
from services.party import CUSTOMER, Party, read_statement
from services.shop_print import draw_logo, header_lines

MAX_STATEMENT_DAYS = 366

_FONTS = Path("/usr/share/fonts/truetype/noto")
_BENGALI = re.compile("[\u0964\u0965\u0980-\u09ff]")
_BN_DIGITS = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")

# Key: (English, Bangla).
_TEXT = {
    "customer_title": ("Customer statement", "গ্রাহকের হিসাব বিবরণী"),
    "supplier_title": ("Supplier statement", "সরবরাহকারীর হিসাব বিবরণী"),
    "phone": ("Phone", "ফোন"),
    "period": ("Period", "সময়কাল"),
    "to": ("to", "থেকে"),
    "day": ("Date", "তারিখ"),
    "what": ("Details", "বিবরণ"),
    "customer_charge": ("Billed", "বিক্রি"),
    "customer_credit": ("Paid or returned", "পরিশোধ বা ফেরত"),
    "supplier_charge": ("Bought", "ক্রয়"),
    "supplier_credit": ("Paid or returned", "পরিশোধ বা ফেরত"),
    "balance": ("Balance", "বাকি"),
    "brought": ("Balance before this period", "আগের জের"),
    "total": ("Total", "মোট"),
    "none": ("Nothing in this period", "এই সময়ে কোনো লেনদেন নেই"),
    "customer_owes": ("The customer owes the shop", "গ্রাহকের কাছে দোকানের পাওনা"),
    "customer_owed": ("The shop owes the customer", "দোকানের কাছে গ্রাহকের পাওনা"),
    "supplier_owes": ("The shop owes the supplier", "দোকানের কাছে সরবরাহকারীর পাওনা"),
    "supplier_owed": ("The supplier owes the shop", "সরবরাহকারীর কাছে দোকানের পাওনা"),
    "settled": ("Nothing is owed", "কোনো বাকি নেই"),
    "customer_minus": (
        "A balance with a minus is owed by the shop to the customer.",
        "বিয়োগ চিহ্নের বাকি মানে টাকাটা দোকানের কাছে গ্রাহক পাবেন।",
    ),
    "supplier_minus": (
        "A balance with a minus is owed by the supplier to the shop.",
        "বিয়োগ চিহ্নের বাকি মানে টাকাটা সরবরাহকারীর কাছে দোকান পাবে।",
    ),
    "printed": ("Printed", "ছাপার সময়"),
    "page": ("Page", "পৃষ্ঠা"),
    "opening_due": ("Opening due", "আগের বাকি"),
    "invoice": ("Invoice", "চালান"),
    "purchase": ("Goods received", "মাল গ্রহণ"),
    "return": ("Return", "ফেরত"),
    "payment": ("Payment", "পরিশোধ"),
    "refund": ("Money given back", "টাকা ফেরত"),
    "cash": ("cash", "নগদ"),
    "bkash": ("bKash", "বিকাশ"),
    "vat_deducted": ("VAT deducted", "উৎসে কর্তিত ভ্যাট"),
    "nagad": ("Nagad", "নগদ মোবাইল"),
    "rocket": ("Rocket", "রকেট"),
    "bank": ("bank", "ব্যাংক"),
    "check": ("cheque", "চেক"),
    "card": ("card", "কার্ড"),
    "sslcommerz": ("SSLCommerz", "SSLCommerz"),
}


class StatementChoice:
    """The days, format and language that both statements take."""

    def __init__(self, date_from: date, date_to: date, format: Literal["json", "pdf"] = "json",
                 lang: Literal["en", "bn"] = "en"):
        if date_to < date_from:
            raise HTTPException(status_code=422, detail="date_to is before date_from")
        if (date_to - date_from).days >= MAX_STATEMENT_DAYS:
            raise HTTPException(status_code=422, detail=f"Choose at most {MAX_STATEMENT_DAYS} days")
        self.days = (date_from, date_to)
        self.as_pdf = format == "pdf"
        self.bn = lang == "bn"


StatementDep = Annotated[StatementChoice, Depends()]


async def answer_statement(ctx, party: Party, party_id: UUID, choice: StatementChoice) -> StatementOut | Response:
    async with ctx.transaction() as conn:
        statement = StatementOut(**await read_statement(conn, party, party_id, *choice.days))
        shop = choice.as_pdf and await conn.fetchrow(
            "SELECT * FROM platform.tenant_settings WHERE tenant_id = $1", ctx.tenant_id
        )
    if not choice.as_pdf:
        return statement
    # A year of sales takes a moment to draw; other requests go on meanwhile.
    pdf = await run_in_threadpool(
        statement_pdf, statement, "customer" if party is CUSTOMER else "supplier", dict(shop or {}),
        ctx.subdomain or "", choice.bn,
    )
    name = f"statement_{choice.days[0]}_to_{choice.days[1]}.pdf"
    return Response(pdf, media_type="application/pdf", headers={"Content-Disposition": f"attachment; filename={name}"})


@cache
def _fonts() -> dict[str, str] | None:
    """The names of the registered fonts, or None where they are not installed.

    Noto's Bengali font has no Latin letters, so every text is written with two fonts.
    """
    files = {"latin": "NotoSans-Regular", "latin_bold": "NotoSans-Bold",
             "bengali": "NotoSansBengali-Regular", "bengali_bold": "NotoSansBengali-Bold"}
    if not all((_FONTS / f"{file}.ttf").exists() for file in files.values()):
        return None
    for file in files.values():
        pdfmetrics.registerFont(TTFont(file, str(_FONTS / f"{file}.ttf")))
    return files


def _marked(word: str, bengali: str) -> str:
    """The word with its font. Shaping takes one font for a whole word, so digits and their comma or
    dash stay together, and Bangla that touches Latin letters gets a space."""
    if not _BENGALI.search(word):
        return escape(word)
    known = pdfmetrics.getFont(bengali).face.charToGlyph
    parts = ["".join(run) for _, run in groupby(word, lambda char: ord(char) in known)]
    return " ".join(f'<font name="{bengali}">{escape(part)}</font>' if ord(part[0]) in known else escape(part)
                    for part in parts)


def _group(whole: str) -> str:
    """12345678 becomes 1,23,45,678, as money is written in Bangladesh."""
    head, tail = whole[:-3], whole[-3:]
    pairs = []
    while head:
        pairs.insert(0, head[-2:])
        head = head[:-2]
    return ",".join([*pairs, tail])


class _Paper:
    def __init__(self, bn: bool):
        self.fonts = _fonts()
        # Without the font Bangla would print as empty boxes.
        self.bn = bn and self.fonts is not None

    def text(self, key: str) -> str:
        return _TEXT[key][self.bn] if key in _TEXT else key

    def digits(self, value: str) -> str:
        return value.translate(_BN_DIGITS) if self.bn else value

    def day(self, value: date) -> str:
        return self.digits(value.strftime("%d-%m-%Y"))

    def money(self, value: Decimal, unit: bool = False) -> str:
        whole, cents = f"{abs(value):.2f}".split(".")
        sign = "-" if round(value, 2) < 0 else ""
        number = self.digits(f"{sign}{_group(whole)}.{cents}")
        return number if not unit else f"৳ {number}" if self.bn else f"BDT {number}"

    def write(self, text: str, size: float = 9, bold: bool = False, align: int = 0, space: float = 0) -> Paragraph:
        suffix = "_bold" if bold else ""
        if self.fonts:
            font = self.fonts[f"latin{suffix}"]
            text = " ".join(_marked(word, self.fonts[f"bengali{suffix}"]) for word in text.split())
        else:
            text = escape(text)
            font = "Helvetica-Bold" if bold else "Helvetica"
        # Shaping joins Bangla letters and puts vowel signs in their place.
        return Paragraph(text, ParagraphStyle(
            "s", fontName=font, fontSize=size, leading=size * 1.5, alignment=align, spaceAfter=space, shaping=1,
        ))


def statement_pdf(statement: StatementOut, kind: str, shop: dict, shop_name: str, bn: bool) -> bytes:
    paper = _Paper(bn)
    text, write, money = paper.text, paper.write, paper.money
    party = statement.party

    title = (shop.get("legal_title_bn") if paper.bn else None) or shop.get("legal_title_en") or shop_name
    story = [write(title, 14, bold=True, align=TA_CENTER)]
    story += [write(line, 8.5, align=TA_CENTER) for line in header_lines(shop, paper.bn)]
    story += [Spacer(0, 3 * mm), write(text(f"{kind}_title"), 13, bold=True, align=TA_CENTER, space=2 * mm)]
    story.append(write(f"{party.name_bn if paper.bn else party.name_en} ({party.code})", 11, bold=True))
    if party.phone:
        story.append(write(f"{text('phone')}: {paper.digits(party.phone)}"))
    first, last = paper.day(statement.date_from), paper.day(statement.date_to)
    story.append(write(f"{text('period')}: {first} {text('to')} {last}", space=2 * mm))

    def right(value: str, bold: bool = False) -> Paragraph:
        return write(value, bold=bold, align=TA_RIGHT)

    rows = [[
        write(text("day"), bold=True), write(text("what"), bold=True), right(text(f"{kind}_charge"), True),
        right(text(f"{kind}_credit"), True), right(text("balance"), True),
    ]]
    rows.append(["", write(text("brought")), "", "", right(money(statement.opening))])
    for line in statement.lines:
        what = text(line.kind)
        if line.method:
            what += f" ({text(line.method)})"
        if line.reference and line.kind != "opening_due":
            what += f" {line.reference}"
        rows.append([
            write(paper.day(line.day)), write(what), right(money(line.charge) if line.charge else ""),
            right(money(line.credit) if line.credit else ""), right(money(line.balance)),
        ])
    if not statement.lines:
        rows.append(["", write(text("none")), "", "", ""])
    rows.append([
        "", write(text("total"), bold=True), right(money(statement.charged), True),
        right(money(statement.credited), True), right(money(statement.closing), True),
    ])
    story.append(Table(rows, colWidths=[24 * mm, 66 * mm, 28 * mm, 32 * mm, 30 * mm], repeatRows=1, style=TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eef1f4")),
        ("LINEBELOW", (0, 0), (-1, -2), 0.3, colors.HexColor("#c9ced6")),
        ("LINEABOVE", (0, -1), (-1, -1), 0.8, colors.black),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3),
    ])))

    closing = round(statement.closing, 2)
    story.append(Spacer(0, 5 * mm))
    if closing:
        who = text(f"{kind}_{'owes' if closing > 0 else 'owed'}")
        story.append(write(f"{who}: {money(abs(closing), unit=True)}", 12, bold=True))
    else:
        story.append(write(text("settled"), 12, bold=True))
    if min([statement.opening, *(line.balance for line in statement.lines)]) < 0:
        story.append(write(text(f"{kind}_minus"), 8.5))

    now: datetime = shop_now()
    printed = f"{text('printed')}: {paper.digits(now.strftime('%d-%m-%Y %H:%M'))}"

    def foot(canvas, doc) -> None:
        if doc.page == 1:
            draw_logo(canvas, shop, 15 * mm, A4[1] - 33 * mm, 25 * mm, 18 * mm)
        note = write(f"{printed} | {text('page')} {paper.digits(str(doc.page))}", 8, align=TA_RIGHT)
        note.wrapOn(canvas, 180 * mm, 10 * mm)
        note.drawOn(canvas, 15 * mm, 8 * mm)

    output = io.BytesIO()
    SimpleDocTemplate(
        output, pagesize=A4, title=f"{_TEXT[f'{kind}_title'][0]} {party.code}", leftMargin=15 * mm, rightMargin=15 * mm,
        topMargin=14 * mm, bottomMargin=16 * mm,
    ).build(story, onFirstPage=foot, onLaterPages=foot)
    return output.getvalue()
