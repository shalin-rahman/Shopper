from __future__ import annotations
from datetime import date
from decimal import Decimal
from typing import Literal
from uuid import UUID
from pydantic import BaseModel, Field, field_validator

from core.clock import shop_today
from schemas.common import FormattedDate

class PartyDues(BaseModel):
    """Above zero: owed by the customer, or to the supplier. Below zero: the other way round."""
    total_due: Decimal = Decimal("0")
    # The day of the oldest invoice or order that is not paid.
    oldest_due_date: date | None = None
    # What was owed before the shop used Shopper, as entered. Payments do not lower it.
    opening_due: Decimal = Decimal("0")
    opening_as_of: date | None = None

class OpeningDueSet(BaseModel):
    amount: Decimal = Field(..., ge=0, max_digits=18, decimal_places=2)
    # Today when left out.
    as_of: date | None = None
    # The amount the form showed. A change made meanwhile by someone else is then not undone.
    previous: Decimal = Field(default=Decimal("0"), ge=0)
    request_id: UUID

    @field_validator("as_of")
    @classmethod
    def not_in_the_future(cls, value: date | None) -> date | None:
        if value and value > shop_today():
            raise ValueError("The day may not be in the future")
        return value

class StatementParty(BaseModel):
    id: UUID
    code: str
    name_en: str
    name_bn: str
    phone: str | None = None

class StatementLineOut(BaseModel):
    day: FormattedDate
    kind: Literal["opening_due", "invoice", "purchase", "return", "payment", "refund"]
    # The number of the paper, or of the invoices a payment was for.
    reference: str | None
    method: str | None
    # What raised and what lowered the amount owed.
    charge: Decimal
    credit: Decimal
    # After this line.
    balance: Decimal

class StatementOut(BaseModel):
    """Balances above zero are owed by the customer, or to the supplier."""
    party: StatementParty
    date_from: FormattedDate
    date_to: FormattedDate
    opening: Decimal
    lines: list[StatementLineOut]
    charged: Decimal
    credited: Decimal
    closing: Decimal
