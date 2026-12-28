"""BIN, NID and TIN: what a valid number looks like, and how typed text becomes one."""

from __future__ import annotations

import re
from decimal import Decimal
from typing import Annotated

from pydantic import AfterValidator

# From this invoice total on, Mushak 6.10 needs the buyer's BIN, NID or TIN.
HIGH_VALUE = Decimal("200000")

_LENGTHS = {"BIN": (13,), "NID": (10, 13, 17), "TIN": (12,)}
_BANGLA = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")


def tax_number(kind: str, value: str | None) -> str | None:
    """The digits alone. None when nothing was typed; ValueError when it cannot be such a number."""
    # A BIN is often printed as 000123456-0101.
    text = re.sub(r"[\s-]", "", value or "").translate(_BANGLA)
    if not text:
        return None
    lengths = _LENGTHS[kind]
    if not re.fullmatch(r"[0-9]+", text) or len(text) not in lengths:
        raise ValueError(f"{kind} must have {' or '.join(map(str, lengths))} digits")
    return text


Bin = Annotated[str | None, AfterValidator(lambda v: tax_number("BIN", v))]
Nid = Annotated[str | None, AfterValidator(lambda v: tax_number("NID", v))]
Tin = Annotated[str | None, AfterValidator(lambda v: tax_number("TIN", v))]
