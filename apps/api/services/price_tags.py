"""Price tags as a PDF: one tag per page for a label printer, or a sheet of 24 on A4."""

from __future__ import annotations

import io
from typing import Any

from reportlab.graphics.barcode import code128
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import inch, mm
from reportlab.pdfgen import canvas

ROLL = (2 * inch, 1 * inch)
A4_COLUMNS, A4_ROWS = 3, 8


def _draw_tag(c: canvas.Canvas, x: float, y: float, width: float, height: float, shop: str, item: Any) -> None:
    pad = 0.05 * inch
    c.setFont("Helvetica-Bold", 6)
    c.drawString(x + pad, y + height - 0.15 * inch, " · ".join(filter(None, [shop, item.get("brand")]))[:34])
    c.setFont("Helvetica", 7)
    # English name: reportlab cannot join Bangla letters correctly.
    c.drawString(x + pad, y + height - 0.28 * inch, str(item["name_en"])[:32])

    value = str(item["barcode"] or item["sku"])
    bar = code128.Code128(value, barHeight=0.38 * inch, barWidth=0.012 * inch)
    room = width - 2 * pad
    if bar.width > room:
        # A long code gets thinner bars so it stays inside the tag.
        bar = code128.Code128(value, barHeight=0.38 * inch, barWidth=0.012 * inch * room / bar.width)
    bar.drawOn(c, x + (width - bar.width) / 2, y + 0.27 * inch)

    c.setFont("Helvetica", 5)
    c.drawString(x + pad, y + 0.18 * inch, str(item["sku"])[:28])
    if item["sell_price"] is not None:
        c.setFont("Helvetica-Bold", 10)
        c.drawRightString(x + width - pad, y + 0.06 * inch, f"BDT {item['sell_price']:,.2f}")


def price_tags_pdf(shop: str, items: list[tuple[Any, int]], layout: str) -> bytes:
    """items is (product row, copies). layout is "roll" or "a4"."""
    tags = [row for row, copies in items for _ in range(copies)]
    buf = io.BytesIO()
    if layout == "roll":
        c = canvas.Canvas(buf, pagesize=ROLL)
        for row in tags:
            _draw_tag(c, 0, 0, *ROLL, shop, row)
            c.showPage()
    else:
        c = canvas.Canvas(buf, pagesize=A4)
        width, height = 70 * mm, 37 * mm
        top = A4[1] - (A4[1] - A4_ROWS * height) / 2
        for index, row in enumerate(tags):
            slot = index % (A4_COLUMNS * A4_ROWS)
            if index and not slot:
                c.showPage()
            line, column = divmod(slot, A4_COLUMNS)
            _draw_tag(c, column * width, top - (line + 1) * height, width, height, shop, row)
        c.showPage()
    c.save()
    return buf.getvalue()
