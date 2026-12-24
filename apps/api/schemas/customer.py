from __future__ import annotations
from decimal import Decimal
from typing import Literal
from uuid import UUID
from datetime import datetime
from pydantic import BaseModel, Field

from core.tax_numbers import Bin, Nid, Tin

# How money is taken or given back at the counter.
CounterMethod = Literal["cash", "bkash", "nagad", "rocket", "bank", "card"]

class CustomerBase(BaseModel):
    code: str = Field(..., min_length=1, max_length=32)
    name_en: str = Field(..., min_length=1)
    name_bn: str | None = None
    phone: str | None = None
    email: str | None = None
    billing_address_en: str | None = None
    billing_address_bn: str | None = None
    bin: Bin = None
    nid: Nid = None
    tin: Tin = None

class CustomerCreate(CustomerBase):
    pass

class CustomerUpdate(BaseModel):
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

class CustomerOut(BaseModel):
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
    created_at: datetime

    model_config = {"from_attributes": True}

class CustomerCollectionCreate(BaseModel):
    customer_id: UUID
    invoice_id: UUID
    amount: Decimal = Field(..., gt=0, max_digits=18, decimal_places=2)
    payment_method: CounterMethod
    reference_no: str | None = None
    notes: str | None = None
    request_id: UUID

class CollectionApply(BaseModel):
    invoice_id: UUID
    amount: Decimal = Field(..., gt=0, max_digits=18, decimal_places=2)
    request_id: UUID

class CustomerCollectionOut(BaseModel):
    id: UUID
    customer_id: UUID
    amount: Decimal
    unapplied_amount: Decimal
    payment_method: str
    reference_no: str | None
    notes: str | None
    created_at: datetime

    model_config = {"from_attributes": True}
