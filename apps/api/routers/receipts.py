from __future__ import annotations
from uuid import UUID
from fastapi import APIRouter, HTTPException, Response, Query
from core.clock import SHOP_TZ
from core.tenant_context import TenantCtxDep
from core.dependencies import StaffDep
from services.buyer import buyer_on_paper, number_line, refuse_opening
from services.packs import PAPER_LINES, paper_price, paper_qty
from services.shop_print import draw_fitted, draw_logo, footer_text, header_lines, payment_lines

router = APIRouter(prefix="/v1/tenant/receipts", tags=["pos"])

@router.get("/{invoice_id}")
async def get_thermal_receipt(
    ctx: TenantCtxDep, 
    invoice_id: UUID, 
    _auth: StaffDep,
    lang: str = Query("en", pattern="^(en|bn)$")
):
    """
    Generates a bilingual Mushak 6.3 receipt for thermal printers (80mm).
    """
    async with ctx.transaction() as conn:
        inv = await conn.fetchrow(
            """
            SELECT * FROM tenant_data.invoices WHERE id = $1
            """, 
            invoice_id
        )
        if not inv:
            raise HTTPException(status_code=404, detail="Invoice not found")
        refuse_opening(inv)
        buyer = await buyer_on_paper(conn, inv)
            
        lines = await conn.fetch(PAPER_LINES, invoice_id)
        tenant_settings = await conn.fetchrow("SELECT * FROM platform.tenant_settings WHERE tenant_id = $1", ctx.tenant_id)

    cols = 42 # 80mm standard
    is_bn = lang == "bn"
    res = []
    
    # 1. Header
    title = (tenant_settings['legal_title_bn' if is_bn else 'legal_title_en'] 
             or tenant_settings['legal_title_en'] or ctx.subdomain)
    res.append(title.center(cols))
    
    res.extend(line.center(cols) for line in header_lines(tenant_settings, is_bn))
        
    mushak_title = "মূসক ৬.৩ - কর চালান" if is_bn else "Mushak 6.3 - Tax Invoice"
    res.append(mushak_title.center(cols))
    res.append("-" * cols)
    
    # 2. Invoice Meta
    inv_label = "চালান নং:" if is_bn else "Inv:"
    date_label = "তারিখ:" if is_bn else "Date:"
    res.append(f"{inv_label} {inv['invoice_no']}")
    res.append(f"{date_label} {inv['created_at'].astimezone(SHOP_TZ).strftime('%Y-%m-%d %H:%M')}")
    
    if buyer["buyer_name_en"] or buyer["buyer_name_bn"]:
        cust_name = (buyer["buyer_name_bn"] if is_bn else None) or buyer["buyer_name_en"] or buyer["buyer_name_bn"]
        res.append(f"{'গ্রাহক' if is_bn else 'Cust'}: {cust_name}")
    if number_line(buyer):
        res.append(number_line(buyer, is_bn))

    res.append("-" * cols)
    
    # 3. Items Header
    if is_bn:
        res.append("বিবরণ          পরিমাণ      মূল্য      মোট")
    else:
        res.append("Item           Qty       Price     Total")
    res.append("-" * cols)
    
    # 4. Items
    for line in lines:
        name = line['name_bn'] if is_bn and line['name_bn'] else line['name_en']
        if not name: name = line['description']
        
        # Multi-line item name support
        name_str = str(name)
        if len(name_str) > 14 or line.get('pack_id'):
            res.append(name_str)
            name_display = ""
        else:
            name_display = name_str.ljust(14)
            
        qty = paper_qty(line, is_bn).rjust(5)
        price = f"{paper_price(line):.0f}".rjust(9)
        total = f"{line['line_total']:.0f}".rjust(10)
        
        if name_display:
            res.append(f"{name_display} {qty} {price} {total}")
        elif len(qty) > 20:
            res.append(qty)
            res.append(f"{' ' * 20} {price} {total}")
        else:
            res.append(f"{qty.rjust(20)} {price} {total}")

    res.append("-" * cols)
    
    # 5. Totals
    def add_total(label_en, label_bn, value):
        label = label_bn if is_bn else label_en
        res.append(f"{label.ljust(25)} {value:>16.2f}")

    add_total("SUBTOTAL:", "সাবটোটাল:", inv['subtotal'])
    add_total("TOTAL VAT:", "মোট মূসক:", inv['total_vat'])
    if inv.get('rounding'):
        add_total("ROUNDING:", "রাউন্ডিং:", inv['rounding'])
    add_total("TOTAL:", "সর্বমোট:", inv['total_amount'])
    res.append("-" * cols)
    add_total("PAID:", "পরিশোধিত:", inv['amount_paid'])
    add_total("DUE:", "বকেয়া:", inv['balance_due'])
    
    res.append("-" * cols)
    wallets = payment_lines(tenant_settings, is_bn)
    if wallets:
        res.extend(wallets)
        res.append("-" * cols)
    footer = footer_text(tenant_settings, is_bn) or (
        "কেনাকাটার জন্য ধন্যবাদ!" if is_bn else "Thank you for shopping!"
    )
    res.append(footer.center(cols))
    res.append("-" * cols)
    res.append("\n\n\n")

    return Response(content="\n".join(res), media_type="text/plain; charset=utf-8")

@router.get("/{invoice_id}/pdf", responses={200: {"content": {"application/pdf": {}}}})
async def get_pdf_receipt(
    ctx: TenantCtxDep, 
    invoice_id: UUID, 
    _auth: StaffDep,
    lang: str = Query("en", pattern="^(en|bn)$")
):
    """
    Generates a formal A4 Mushak 6.3 PDF Tax Invoice.
    """
    import io
    from pathlib import Path
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import inch
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    
    async with ctx.transaction() as conn:
        inv = await conn.fetchrow(
            """
            SELECT * FROM tenant_data.invoices WHERE id = $1
            """, 
            invoice_id
        )
        if not inv:
            raise HTTPException(status_code=404, detail="Invoice not found")
        refuse_opening(inv)
        buyer = await buyer_on_paper(conn, inv)
        
        lines = await conn.fetch(PAPER_LINES, invoice_id)
        settings = await conn.fetchrow("SELECT * FROM platform.tenant_settings WHERE tenant_id = $1", ctx.tenant_id)

    is_bn = lang == "bn"
    regular_font = "Helvetica"
    bold_font = "Helvetica-Bold"
    use_unicode_bn = False

    if is_bn:
        font_candidates = [
            "/usr/share/fonts/truetype/noto/NotoSansBengali-Regular.ttf",
            "/usr/share/fonts/truetype/noto/NotoSerifBengali-Regular.ttf",
            "/usr/share/fonts/truetype/lohit-bengali/Lohit-Bengali.ttf",
        ]
        for candidate in font_candidates:
            if Path(candidate).exists():
                try:
                    if "ShopperBn" not in pdfmetrics.getRegisteredFontNames():
                        pdfmetrics.registerFont(TTFont("ShopperBn", candidate))
                    regular_font = "ShopperBn"
                    bold_font = "ShopperBn"
                    use_unicode_bn = True
                except Exception:
                    pass
                break

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    width, height = A4

    def _txt(bn_val: str | None, en_val: str | None) -> str:
        if use_unicode_bn and bn_val:
            return bn_val
        return en_val or bn_val or ""

    legal_title = _txt(
        settings['legal_title_bn'] if settings else None,
        settings['legal_title_en'] if settings else ctx.subdomain,
    ) or ctx.subdomain
    cust_name = _txt(buyer['buyer_name_bn'], buyer['buyer_name_en']) or ('নগদ' if use_unicode_bn else 'Cash')

    # PDF Header
    draw_logo(c, settings, 1*inch, height - 1.2*inch, 1*inch, 0.7*inch)
    c.setFont(bold_font, 14)
    c.drawCentredString(width/2, height - 0.7*inch, legal_title)
    c.setFont(regular_font, 9)
    y = height - 0.9*inch
    for text in header_lines(settings, use_unicode_bn):
        c.drawCentredString(width/2, y, text)
        y -= 0.15*inch
    # Everything below the header moves down when the header is long.
    top = min(height - 1.6*inch, y - 0.2*inch)
    c.setFont(bold_font, 16)
    c.drawCentredString(width/2, top, "মূসক ৬.৩ - কর চালান" if use_unicode_bn else "Mushak 6.3 - Tax Invoice")
    c.setFont(regular_font, 10)
    
    # Invoice Meta
    c.setFont(regular_font, 10)
    c.drawString(1*inch, top - 0.4*inch, f"{'চালান নং' if use_unicode_bn else 'Invoice No'}: {inv['invoice_no']}")
    c.drawString(1*inch, top - 0.6*inch, f"{'তারিখ' if use_unicode_bn else 'Date'}: {inv['created_at'].astimezone(SHOP_TZ).strftime('%Y-%m-%d %H:%M')}")
    
    c.drawString(width - 3*inch, top - 0.4*inch, f"{'গ্রাহক' if use_unicode_bn else 'Customer'}: {cust_name}")
    c.drawString(width - 3*inch, top - 0.6*inch, f"{'ফোন' if use_unicode_bn else 'Phone'}: {buyer['phone'] or '-'}")
    y = top - 0.8*inch
    address = _txt(buyer['buyer_address_bn'], buyer['buyer_address_en'])
    for text in (address and f"{'ঠিকানা' if use_unicode_bn else 'Address'}: {address}", number_line(buyer, use_unicode_bn)):
        if text:
            c.drawString(1*inch, y, text[:95])
            y -= 0.2*inch
    
    # Table Header
    y = top - 1.4*inch
    c.line(1*inch, y, width - 1*inch, y)
    c.drawString(1.1*inch, y - 0.2*inch, "পণ্য / SKU" if use_unicode_bn else "Item / SKU")
    c.drawString(3*inch, y - 0.2*inch, "পরিমাণ" if use_unicode_bn else "Qty")
    c.drawString(4*inch, y - 0.2*inch, "মূল্য" if use_unicode_bn else "Price")
    c.drawString(5*inch, y - 0.2*inch, "মূসক" if use_unicode_bn else "VAT")
    c.drawString(6*inch, y - 0.2*inch, "মোট" if use_unicode_bn else "Total")
    c.line(1*inch, y - 0.3*inch, width - 1*inch, y - 0.3*inch)
    
    y -= 0.5*inch
    for line in lines:
        item_name = _txt(line.get('name_bn'), line.get('name_en') or line.get('description'))
        sku = line.get('sku')
        label = f"{item_name} ({sku})" if sku else item_name
        vat_val = line.get('vat_amount') or 0
        c.drawString(1.1*inch, y, label[:32])
        draw_fitted(c, 3*inch, y, paper_qty(line, use_unicode_bn), 0.95*inch, regular_font, 10)
        c.drawString(4*inch, y, f"{paper_price(line):.2f}")
        c.drawString(5*inch, y, f"{vat_val:.2f}")
        c.drawString(6*inch, y, f"{line['line_total']:.2f}")
        y -= 0.25*inch
        if y < 1.5*inch:
            c.showPage()
            c.setFont(regular_font, 10)
            y = height - 1*inch
            
    c.line(1*inch, y, width - 1*inch, y)
    y -= 0.3*inch
    c.drawString(4.5*inch, y, "সাবটোটাল:" if use_unicode_bn else "Subtotal:")
    c.drawRightString(width - 1.1*inch, y, f"{inv['subtotal']:.2f}")
    y -= 0.2*inch
    c.drawString(4.5*inch, y, "মোট মূসক:" if use_unicode_bn else "Total VAT:")
    c.drawRightString(width - 1.1*inch, y, f"{inv['total_vat']:.2f}")
    if inv.get('rounding'):
        y -= 0.2*inch
        c.drawString(4.5*inch, y, "রাউন্ডিং:" if use_unicode_bn else "Rounding:")
        c.drawRightString(width - 1.1*inch, y, f"{inv['rounding']:.2f}")
    y -= 0.25*inch
    c.setFont(bold_font, 12)
    c.drawString(4.5*inch, y, "সর্বমোট:" if use_unicode_bn else "GRAND TOTAL:")
    c.drawRightString(width - 1.1*inch, y, f"{inv['total_amount']:.2f}")

    c.setFont(regular_font, 9)
    closing = payment_lines(settings, use_unicode_bn) + [footer_text(settings, use_unicode_bn)]
    closing = [text for text in closing if text]
    y -= 0.4*inch
    if y - 0.16*inch * len(closing) < 0.5*inch:
        c.showPage()
        c.setFont(regular_font, 9)
        y = height - 1*inch
    for text in closing:
        c.drawString(1*inch, y, text)
        y -= 0.16*inch
    
    c.showPage()
    c.save()
    
    return Response(content=buf.getvalue(), media_type="application/pdf")
