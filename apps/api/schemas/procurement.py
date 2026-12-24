from __future__ import annotations
from decimal import Decimal
from typing import Literal
from uuid import UUID
from datetime import datetime
from pydantic import BaseModel, Field

from core.tax_numbers import Bin, Nid, Tin
from schemas.party import PartyDues

class DebitNoteOut(BaseModel):
    id: UUID
    note_no: str
    reference_id: UUID | None
    reason: str | None
    total_adjustment: Decimal
    created_at: datetime

    model_config = {"from_attributes": True}

class PurchaseReturnCreate(BaseModel):
    po_id: UUID
    reason: str
    items: list[dict] # {product_id: UUID, qty: Decimal}
    # The same id on a retry, so it counts once.
    request_id: UUID | None = None

class SupplierBase(BaseModel):
    code: str = Field(..., min_length=1, max_length=32)
    name_en: str = Field(..., min_length=1)
    name_bn: str | None = None
    contact_person: str | None = None
    phone: str | None = None
    email: str | None = None
    address: str | None = None
    bin: Bin = None
    nid: Nid = None
    tin: Tin = None

class SupplierCreate(SupplierBase):
    payment_terms_days: int | None = Field(default=None, ge=0, le=3650)

class SupplierUpdate(BaseModel):
    name_en: str | None = Field(default=None, min_length=1)
    name_bn: str | None = Field(default=None, min_length=1)
    contact_person: str | None = None
    phone: str | None = None
    email: str | None = None
    address: str | None = None
    # Sent as null or empty, a number is removed; left out, it stays.
    bin: Bin = None
    nid: Nid = None
    tin: Tin = None
    # The same: null removes it.
    payment_terms_days: int | None = Field(default=None, ge=0, le=3650)

class SupplierOut(PartyDues):
    id: UUID
    tenant_id: UUID
    code: str
    name_en: str
    name_bn: str
    contact_person: str | None = None
    phone: str | None = None
    email: str | None = None
    address: str | None = None
    bin: str | None = None
    nid: str | None = None
    tin: str | None = None
    # Days to pay after goods are received, as agreed. Not used in any sum.
    payment_terms_days: int | None = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}

class POLineBase(BaseModel):
    product_id: UUID
    qty: Decimal = Field(..., gt=0)
    unit_cost: Decimal = Field(..., ge=0)

class POLineCreate(POLineBase):
    pass

class POLineOut(POLineBase):
    id: UUID
    line_total: Decimal

    model_config = {"from_attributes": True}

class POCreate(BaseModel):
    supplier_id: UUID
    po_no: str = Field(..., min_length=1, max_length=64)
    lines: list[POLineCreate] = Field(..., min_length=1)

class POOut(BaseModel):
    id: UUID
    tenant_id: UUID
    supplier_id: UUID
    po_no: str
    status: str
    total_amount: Decimal
    amount_paid: Decimal
    balance_due: Decimal
    # What the shop owed before it used Shopper. Not a purchase.
    is_opening: bool = False
    created_at: datetime
    updated_at: datetime
    lines: list[POLineOut] = []

    model_config = {"from_attributes": True}

class SupplierPaymentCreate(BaseModel):
    supplier_id: UUID
    po_id: UUID | None = None
    payment_no: str = Field(..., min_length=1, max_length=64)
    amount: Decimal = Field(..., gt=0, max_digits=18, decimal_places=2)
    payment_method: Literal["cash", "bank", "check", "bkash", "nagad", "rocket"]
    ref_no: str | None = None
    # Without an order, more than the shop owes this supplier is only taken as an advance.
    is_advance: bool = False
    # The same id on a retry, so it counts once.
    request_id: UUID | None = None

class SupplierPaymentOut(BaseModel):
    id: UUID
    tenant_id: UUID
    supplier_id: UUID
    po_id: UUID | None
    payment_no: str
    amount: Decimal
    payment_method: str
    ref_no: str | None
    is_advance: bool = False
    created_at: datetime

    model_config = {"from_attributes": True}
