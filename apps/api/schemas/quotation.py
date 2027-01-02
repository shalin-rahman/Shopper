"""Quotations: a priced offer, made into one draft sale when the customer agrees (D55)."""
from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field

from schemas.common import OptionalText
from schemas.invoice import InvoiceLineCreate


class QuotationCreate(BaseModel):
    customer_id: UUID | None = None
    lines: list[InvoiceLineCreate] = Field(..., min_length=1, max_length=500)
    discount: Decimal = Field(default=Decimal("0"), ge=0)
    notes: OptionalText = None
    # Left out: the customer's delivery address and the shop's usual terms.
    delivery_address: OptionalText = None
    delivered_by: OptionalText = None
    salesperson_id: UUID | None = None
    terms: OptionalText = None
    # Sending it again returns the quotation it made the first time.
    request_id: UUID


class QuotationLineOut(BaseModel):
    """As quoted: the price is for what the quantity counts, one pack or one unit."""
    description: str | None = None
    name_en: str | None = None
    name_bn: str | None = None
    unit: str | None = None
    qty: Decimal
    pack_id: UUID | None = None
    pack_qty: Decimal | None = None
    pack_name_en: str | None = None
    pack_name_bn: str | None = None
    price: Decimal
    vat_rate_pct: Decimal
    amount: Decimal


class QuotationOut(BaseModel):
    id: UUID
    quotation_no: str
    branch_id: UUID | None = None
    customer_id: UUID | None = None
    customer_name_en: str | None = None
    customer_name_bn: str | None = None
    customer_phone: str | None = None
    lines: list[QuotationLineOut]
    # The sum of the lines and the discount as typed. VAT is inside them when `prices_include_vat`.
    subtotal: Decimal
    discount: Decimal
    total_vat: Decimal
    rounding: Decimal
    total_amount: Decimal
    prices_include_vat: bool
    terms: str | None = None
    valid_until: date
    expired: bool
    # The draft sale made from it, and how that stands now.
    invoice_id: UUID | None = None
    invoice_no: str | None = None
    # A cancelled invoice leaves the quotation free to be used again.
    invoice_status: str | None = None
    invoice_status: str | None = None
    created_at: datetime


class QuotationInvoice(BaseModel):
    # An expired quotation is refused until someone says its old prices still stand.
    accept_expired: bool = False
