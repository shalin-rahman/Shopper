"""The shop's own details on printed papers: header, payment details, footer and logo."""

from __future__ import annotations

import base64
import binascii
import io
from typing import Any

from reportlab.lib.utils import ImageReader


def _get(settings: Any, key: str) -> str:
    if not settings:
        return ""
    return str(dict(settings).get(key) or "").strip()


def _pick(settings: Any, key: str, bn: bool) -> str:
    """The Bangla field when asked for and filled in, else the English one."""
    return (_get(settings, f"{key}_bn") if bn else "") or _get(settings, f"{key}_en")


def shop_name(settings: Any, bn: bool = False, fallback: str = "") -> str:
    return _pick(settings, "legal_title", bn) or fallback


def header_lines(settings: Any, bn: bool = False) -> list[str]:
    """Lines under the shop name: address, contacts and tax numbers."""
    labels = (
        ("phone", "ফোন" if bn else "Phone"),
        ("email", "ইমেইল" if bn else "Email"),
        ("website", "ওয়েবসাইট" if bn else "Web"),
        ("bin", "বিআইএন" if bn else "BIN"),
        ("tin", "টিআইএন" if bn else "TIN"),
        ("trade_license_no", "ট্রেড লাইসেন্স" if bn else "Trade licence"),
    )
    lines = [_pick(settings, "address", bn)]
    lines += [f"{label}: {_get(settings, key)}" for key, label in labels if _get(settings, key)]
    return [line for line in lines if line]


def at_branch(settings: Any, branch: Any) -> dict:
    """The settings as printed for a branch's sale: its address and phone when filled.

    BIN, TIN and trade licence stay the shop's.
    """
    shop = dict(settings) if settings else {}
    if _get(branch, "address_en"):
        shop["address_en"] = _get(branch, "address_en")
        shop["address_bn"] = _get(branch, "address_bn")
    elif _get(branch, "address_bn"):
        shop["address_bn"] = _get(branch, "address_bn")
    if _get(branch, "phone"):
        shop["phone"] = _get(branch, "phone")
    return shop


def branch_line(settings: Any, branch: Any, bn: bool = False) -> str:
    """The branch on a line of its own, for the Mushak form that keeps the registered address.

    Empty when the shop turned it off, and for the main branch with nothing of its own.
    """
    if not branch or not dict(settings or {}).get("mushak_branch_line", True):
        return ""
    address, phone = _pick(branch, "address", bn), _get(branch, "phone")
    if dict(branch).get("is_main") and not (address or phone):
        return ""
    parts = [f"{'শাখা' if bn else 'Branch'}: {_get(branch, 'name')}", address,
             f"{'ফোন' if bn else 'Phone'}: {phone}" if phone else ""]
    return ", ".join(part for part in parts if part)


def payment_lines(settings: Any, bn: bool = False) -> list[str]:
    """Where a customer can pay: bank account and mobile wallet numbers."""
    fields = (
        ("bank_name", "ব্যাংক" if bn else "Bank"),
        ("bank_branch", "শাখা" if bn else "Branch"),
        ("bank_account_name", "হিসাবের নাম" if bn else "A/C name"),
        ("bank_account_no", "হিসাব নম্বর" if bn else "A/C no"),
        ("bank_routing_no", "রাউটিং নম্বর" if bn else "Routing no"),
        ("pay_bkash_no", "বিকাশ" if bn else "bKash"),
        ("pay_nagad_no", "নগদ" if bn else "Nagad"),
        ("pay_rocket_no", "রকেট" if bn else "Rocket"),
    )
    return [f"{label}: {_get(settings, key)}" for key, label in fields if _get(settings, key)]


def footer_text(settings: Any, bn: bool = False) -> str:
    return _pick(settings, "invoice_footer", bn)


def till_papers(settings: Any, fallback_name: str) -> dict[str, dict]:
    """What a till prints about its shop, in both languages. The BIN is one of the header lines."""
    return {
        lang: {
            "name": shop_name(settings, bn, fallback_name),
            "header": header_lines(settings, bn),
            "payment": payment_lines(settings, bn),
            "footer": footer_text(settings, bn),
        }
        for lang, bn in (("en", False), ("bn", True))
    }


def logo_image(settings: Any) -> ImageReader | None:
    """The uploaded logo. A web address is not fetched, so the server never calls out to it."""
    head, _, data = _get(settings, "logo_url").partition(";base64,")
    if not head.startswith("data:image/") or not data:
        return None
    try:
        image = ImageReader(io.BytesIO(base64.b64decode(data, validate=True)))
        image.getSize()
    except (binascii.Error, ValueError, OSError):
        return None
    return image


def draw_logo(canvas, settings: Any, x: float, y: float, width: float, height: float) -> None:
    image = logo_image(settings)
    if image:
        canvas.drawImage(image, x, y, width, height, preserveAspectRatio=True, mask="auto")


def draw_fitted(c, x: float, y: float, text: str, width: float, font: str, size: float) -> None:
    """Text in a column: smaller when it is too wide, such as "12 carton (1440 pcs)"."""
    needed = c.stringWidth(text, font, size)
    c.setFont(font, max(5, min(size, size * width / needed)) if needed else size)
    c.drawString(x, y, text)
    c.setFont(font, size)
