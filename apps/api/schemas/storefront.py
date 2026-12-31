from __future__ import annotations
from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID
from pydantic import BaseModel, Field, StringConstraints

class StorefrontProductOut(BaseModel):
    id: UUID
    sku: str
    name_en: str
    name_bn: str
    description_en: str | None = None
    description_bn: str | None = None
    unit: str
    sell_price: Decimal | None = None
    mrp: Decimal | None = None
    vat_rate_pct: Decimal
    barcode: str | None = None
    qr_payload: str | None = None
    tenant_subdomain: str | None = None

class StorefrontOrderingOut(BaseModel):
    orders_enabled: bool = False
    delivery_enabled: bool = False
    delivery_fee: Decimal = Decimal("0")
    delivery_vat_rate_pct: Decimal = Decimal("0")
    prices_include_vat: bool = False

class StorefrontProductListResponse(BaseModel):
    tenant: str
    products: list[StorefrontProductOut]
    total: int
    ordering: StorefrontOrderingOut = StorefrontOrderingOut()

Fulfilment = Literal["pickup", "delivery"]
Progress = Literal["preparing", "ready", "on_the_way", "done"]

def _text(most: int, least: int = 0):
    return Annotated[str, StringConstraints(strip_whitespace=True, min_length=least, max_length=most)]

class StorefrontOrderLineIn(BaseModel):
    product_id: UUID
    qty: Decimal = Field(gt=0, le=1000, decimal_places=3)

class StorefrontOrderCreate(BaseModel):
    """A request from the public page. Prices are the shop's, never the sender's."""
    request_id: UUID
    name: _text(100, 1)
    phone: _text(20, 1)
    fulfilment: Fulfilment = "pickup"
    address: _text(300) | None = None
    note: _text(300) | None = None
    lines: list[StorefrontOrderLineIn] = Field(..., min_length=1, max_length=50)

class StorefrontOrderPlacedOut(BaseModel):
    id: UUID
    ref: str
    total: Decimal

class OrderLineOut(BaseModel):
    product_id: UUID | None = None
    description: str
    qty: Decimal
    unit_price: Decimal
    vat_rate_pct: Decimal

class OrderOut(BaseModel):
    id: UUID
    ref: str
    customer_name: str
    phone: str
    fulfilment: Fulfilment
    address: str | None = None
    note: str | None = None
    lines: list[OrderLineOut]
    prices_include_vat: bool
    total: Decimal
    status: Literal["new", "accepted", "rejected"]
    progress: Progress | None = None
    invoice_id: UUID | None = None
    invoice_no: str | None = None
    invoice_status: str | None = None
    balance_due: Decimal | None = None
    created_at: datetime

class OrderProgressUpdate(BaseModel):
    progress: Progress
