"""The shop's Bangla QR (EMVCo merchant-presented): check the text, and put a bill's amount in it.

The till has the same code in `lib/core/bangla_qr.dart`; both read `tests/unit/bangla_qr.json`.
"""
from __future__ import annotations

from decimal import Decimal

_DIGITS = frozenset("0123456789")


def _crc(text: str) -> str:
    """CRC-16/CCITT-FALSE as 4 capital hex digits."""
    crc = 0xFFFF
    for byte in text.encode("utf-8"):
        crc ^= byte << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021 if crc & 0x8000 else crc << 1) & 0xFFFF
    return f"{crc:04X}"


def parse(text: str) -> list[tuple[str, str]]:
    """The fields of a Bangla QR in their order, without the CRC. ValueError when it is not one."""
    text = text.strip()
    fields: list[tuple[str, str]] = []
    at = 0
    while at < len(text):
        head = text[at:at + 4]
        if len(head) < 4 or not _DIGITS.issuperset(head):
            raise ValueError("not an EMVCo QR text")
        value = text[at + 4:at + 4 + int(head[2:])]
        if len(value) != int(head[2:]) or not value:
            raise ValueError("the QR text is cut off")
        fields.append((head[:2], value))
        at += 4 + len(value)
    tags = [tag for tag, _ in fields]
    found = dict(fields)
    if len(found) != len(tags) or found.get("00") != "01" or tags[0] != "00" or tags[-1] != "63":
        raise ValueError("not an EMVCo QR text")
    if len(found["63"]) != 4 or _crc(text[:-4]) != found["63"].upper():
        raise ValueError("the QR text has a wrong check code")
    if found.get("53") != "050" or found.get("58") != "BD":
        raise ValueError("the QR is not for taka in Bangladesh")
    if not any("02" <= tag <= "51" for tag in tags):
        raise ValueError("the QR names no merchant account")
    return fields[:-1]


def with_amount(text: str, amount: Decimal) -> str:
    """The same QR for one payment of `amount`."""
    if amount <= 0:
        raise ValueError("the amount must be above zero")
    out = ""
    for tag, value in parse(text):
        if tag in ("01", "54"):
            continue
        out += f"{tag}{len(value):02d}{value}"
        if tag == "00":
            out += "010212"
        elif tag == "53":
            money = f"{amount:.2f}"
            out += f"54{len(money):02d}{money}"
    out += "6304"
    return out + _crc(out)
