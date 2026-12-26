"""Shop details on printed papers, and price tag PDFs."""

import base64
import io
import re
from decimal import Decimal

import pytest
from PIL import Image
from pydantic import ValidationError

from schemas import TenantSettingsUpdate
from services.price_tags import price_tags_pdf
from services.shop_print import at_branch, footer_text, header_lines, logo_image, payment_lines


def _png() -> str:
    buf = io.BytesIO()
    Image.new("RGB", (4, 4), "red").save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def test_only_filled_details_are_printed():
    shop = {"address_en": "12 Road", "phone": "017", "bank_name": "Sonali Bank", "bank_branch": "Motijheel"}
    assert header_lines(shop) == ["12 Road", "Phone: 017"]
    assert payment_lines(shop) == ["Bank: Sonali Bank", "Branch: Motijheel"]
    assert footer_text(shop) == ""
    assert header_lines(None) == []


def test_bangla_falls_back_to_english():
    shop = {"address_en": "12 Road", "invoice_footer_en": "Thanks", "invoice_footer_bn": "ধন্যবাদ"}
    assert header_lines(shop, bn=True) == ["12 Road"]
    assert footer_text(shop, bn=True) == "ধন্যবাদ"


def test_logo_reads_an_upload_and_never_fetches_an_address():
    assert logo_image({"logo_url": _png()}).getSize() == (4, 4)
    assert logo_image({"logo_url": "https://example.com/logo.png"}) is None
    assert logo_image({"logo_url": "data:image/png;base64,bm90IGFuIGltYWdl"}) is None


@pytest.mark.parametrize("bad", ["javascript:alert(1)", "data:image/svg+xml;base64,AA==", "file:///etc/passwd"])
def test_logo_setting_rejects_other_schemes(bad):
    with pytest.raises(ValidationError):
        TenantSettingsUpdate(logo_url=bad)


@pytest.mark.parametrize("layout,pages", [("roll", 30), ("a4", 2)])
def test_price_tag_pages(layout, pages):
    item = {"sku": "A-1" * 20, "barcode": None, "name_en": "Rice", "sell_price": Decimal("72.5")}
    pdf = price_tags_pdf("Shop", [(item, 30)], layout)
    assert pdf.startswith(b"%PDF")
    assert len(re.findall(rb"/Type /Page\b", pdf)) == pages


SHOP = {"address_en": "12 Road", "address_bn": "১২ রোড", "phone": "017", "bin": "000123"}


def test_a_branch_with_an_address_and_phone_replaces_the_shops():
    branch = {"address_en": "3 Ghat", "address_bn": None, "phone": "018"}
    at = at_branch(SHOP, branch)
    assert header_lines(at) == ["3 Ghat", "Phone: 018", "BIN: 000123"]
    # A Bangla paper never shows the shop's address for a branch that has its own.
    assert header_lines(at, bn=True)[0] == "3 Ghat"


def test_a_branch_fills_only_what_it_has():
    assert header_lines(at_branch(SHOP, {"address_en": None, "address_bn": None, "phone": None})) == header_lines(SHOP)
    assert header_lines(at_branch(SHOP, None)) == header_lines(SHOP)
    at = at_branch(SHOP, {"address_en": None, "address_bn": "৩ ঘাট", "phone": None})
    assert header_lines(at)[0] == "12 Road"
    assert header_lines(at, bn=True)[0] == "৩ ঘাট"
    assert header_lines(at_branch(None, {"address_en": "3 Ghat", "address_bn": None, "phone": None})) == ["3 Ghat"]
