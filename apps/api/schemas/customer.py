from __future__ import annotations
from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID
from datetime import datetime
from pydantic import BaseModel, Field, StringConstraints, model_validator

from core.tax_numbers import Bin, Nid, Tin
from schemas.common import Attributes, OptionalText
from schemas.party import PartyDues

# How money is taken or given back at the counter.
CounterMethod = Literal["cash", "bkash", "nagad", "rocket", "bank", "card"]

# Spaces around a code are dropped before its length is checked.
CustomerCode = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=32)]

# A label for lists. It changes no price.
CustomerType = Literal["retail", "wholesale"]

class CustomerBase(BaseModel):
    code: CustomerCode
    name_en: str = Field(..., min_length=1)
    name_bn: str | None = None
    phone: str | None = None
    email: str | None = None
    billing_address_en: str | None = None
    billing_address_bn: str | None = None
    bin: Bin = None
    nid: Nid = None
    tin: Tin = None

class CreditTerms(BaseModel):
    """How much a customer may owe. Only managers send these fields.

    Not allowed: nothing. Unlimited: any amount. Else the customer's own limit, or without one the
    shop's default.
    """
    credit_allowed: bool = True
    credit_unlimited: bool = False
    credit_limit: Decimal | None = Field(default=None, ge=0, max_digits=18, decimal_places=2)

    @model_validator(mode="after")
    def one_limit(self):
        if self.credit_unlimited and self.credit_limit is not None:
            raise ValueError("Send a credit limit or no limit, not both")
        return self

class CustomerCreate(CustomerBase, CreditTerms):
    #: Left out: the server gives the next `C` number.
    code: CustomerCode | None = None
    customer_type: CustomerType = "retail"
    delivery_address: OptionalText = None
    attributes: Attributes = Field(default_factory=dict)

class CustomerUpdate(CreditTerms):
    name_en: str | None = Field(default=None, min_length=1)
    name_bn: str | None = Field(default=None, min_length=1)
    phone: str | None = None
    email: str | None = None
    billing_address_en: str | None = None
    billing_address_bn: str | None = None
    # Sent as null or empty, a number is removed; left out, it stays.
    bin: Bin = None
    nid: Nid = None
    tin: Tin = None
    # Left out or null, the type stays.
    customer_type: CustomerType | None = None
    # As the numbers above. Custom fields are replaced as a whole.
    delivery_address: OptionalText = None
    attributes: Attributes = None

class CustomerOut(PartyDues):
    id: UUID
    tenant_id: UUID
    code: str
    name_en: str
    name_bn: str
    phone: str | None
    email: str | None
    billing_address_en: str | None
    billing_address_bn: str | None
    bin: str | None = None
    nid: str | None = None
    tin: str | None = None
    credit_allowed: bool = True
    credit_unlimited: bool = False
    credit_limit: Decimal | None = None
    customer_type: CustomerType = "retail"
    delivery_address: str | None = None
    attributes: dict[str, str] = Field(default_factory=dict)
    created_at: datetime

    model_config = {"from_attributes": True}

class CustomerCollectionCreate(BaseModel):
    customer_id: UUID
    invoice_id: UUID
    amount: Decimal = Field(..., gt=0, max_digits=18, decimal_places=2)
    payment_method: CounterMethod
    bank_account_id: UUID | None = None
    reference_no: str | None = None
    notes: str | None = None
    request_id: UUID

class CollectionApply(BaseModel):
    invoice_id: UUID
    amount: Decimal = Field(..., gt=0, max_digits=18, decimal_places=2)
    request_id: UUID

class CustomerCollectionOut(BaseModel):
    # Filled by the list only.
    customer_code: str | None = None
    customer_en: str | None = None
    customer_bn: str | None = None
    voided_at: datetime | None = None
    void_reason: str | None = None
    voided_by_name: str | None = None
    replaces_id: UUID | None = None
    id: UUID
    customer_id: UUID
    amount: Decimal
    unapplied_amount: Decimal
    payment_method: str
    reference_no: str | None
    notes: str | None
    created_at: datetime
    # Filled by the list only: what this row replaced, newest first.
    earlier: list["CustomerCollectionOut"] = []

    model_config = {"from_attributes": True}
