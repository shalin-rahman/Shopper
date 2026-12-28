from __future__ import annotations
from datetime import date, datetime
from typing import Any, Annotated
from pydantic import AfterValidator, BeforeValidator, PlainSerializer, StringConstraints

def parse_date(v: Any) -> date:
    if isinstance(v, date) and not isinstance(v, datetime):
        return v
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, str):
        for fmt in ("%d-%m-%Y", "%Y-%m-%d"):
            try:
                return datetime.strptime(v.strip(), fmt).date()
            except ValueError:
                pass
    raise ValueError("Invalid date format, expected dd-MM-yyyy or YYYY-MM-DD")

FormattedDate = Annotated[
    date,
    BeforeValidator(parse_date),
    PlainSerializer(lambda v: v.strftime("%d-%m-%Y"), return_type=str),
]

# An optional detail: trimmed, and nothing when it is left empty.
OptionalText = Annotated[
    Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)] | None,
    AfterValidator(lambda v: v or None),
]

def clean_attributes(value: dict[str, str] | None) -> dict[str, str]:
    cleaned = {k.strip(): v.strip() for k, v in (value or {}).items() if k.strip() and v.strip()}
    if len(cleaned) > 20 or any(len(k) > 40 or len(v) > 200 for k, v in cleaned.items()):
        raise ValueError("At most 20 custom fields, with names up to 40 and values up to 200 characters")
    return cleaned

# A shop's own fields, by name. Null counts as none.
Attributes = Annotated[dict[str, str] | None, AfterValidator(clean_attributes)]
