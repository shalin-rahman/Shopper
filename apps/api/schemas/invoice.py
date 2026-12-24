from __future__ import annotations
from decimal import ROUND_HALF_UP, Decimal
from uuid import UUID
from datetime import datetime
from pydantic import BaseModel, Field, computed_field
from schemas.customer import CounterMethod, CustomerCreate

class InvoiceLineBase(BaseModel):
    product_id: UUID | None = None
    description: str = Field(..., min_length=1)
    qty: Decimal = Field(..., gt=0)
    unit_price: Decimal = Field(..., ge=0)
    vat_rate_pct: Decimal = Field(default=Decimal("0"), ge=0)

class InvoiceLineCreate(InvoiceLineBase):
    pass

class InvoiceLineOut(InvoiceLineBase):
    id: UUID
    vat_amount: Decimal
    line_total: Decimal

    model_config = {"from_attributes": True}

class InvoiceCreate(BaseModel):
    customer_id: UUID | None = None
    customer_data: CustomerCreate | None = None # Smart inline saving
    invoice_no: str = Field(..., min_length=1, max_length=128)
    lines: list[InvoiceLineCreate] = Field(..., min_length=1)
    discount: Decimal = Field(default=Decimal("0"), ge=0)
    notes: str | None = None

class InvoiceOut(BaseModel):
    id: UUID
    tenant_id: UUID
    branch_id: UUID | None = None
    customer_id: UUID | None
    invoice_no: str
    # What the till took down about the buyer; the sale may have no customer record.
    buyer_name_en: str | None = None
    phone: str | None = None
    subtotal: Decimal
    discount: Decimal = Decimal("0")
    total_vat: Decimal
    total_amount: Decimal
    amount_paid: Decimal
    balance_due: Decimal
    status: str
    notes: str | None
    created_at: datetime
    updated_at: datetime
    lines: list[InvoiceLineOut] = []

    model_config = {"from_attributes": True}

    @computed_field
    @property
    def refund_due(self) -> Decimal:
        """Money the shop holds above the invoice total, after a return or an overpayment."""
        over = (self.amount_paid - self.total_amount).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        return max(Decimal("0.00"), over)

class InvoicePaymentCreate(BaseModel):
    amount: Decimal = Field(..., gt=0, max_digits=18, decimal_places=2)
    payment_method: CounterMethod
    reference_no: str | None = Field(default=None, max_length=128)
    request_id: UUID

class ReturnRefund(BaseModel):
    payment_method: CounterMethod
    reference_no: str | None = Field(default=None, max_length=128)
    request_id: UUID

class InvoiceRefundCreate(ReturnRefund):
    amount: Decimal = Field(..., gt=0, max_digits=18, decimal_places=2)
    note: str | None = Field(default=None, max_length=500)

class SalesReturnCreate(BaseModel):
    invoice_id: UUID
    reason: str
    items: list["SalesReturnLineCreate"] = Field(..., min_length=1)
    # Give back everything the invoice then holds above its total.
    refund: ReturnRefund | None = None
    # The same id on a retry, so the return counts once.
    request_id: UUID | None = None

class SalesReturnLineCreate(BaseModel):
    product_id: UUID
    qty: Decimal = Field(..., gt=0)

class CreditNoteOut(BaseModel):
    id: UUID
    note_no: str
    invoice_id: UUID
    reason: str | None
    total_adjustment: Decimal
    discount_amount: Decimal = Decimal("0")
    created_at: datetime

    model_config = {"from_attributes": True}


class CheckoutLinkOut(BaseModel):
    invoice_id: UUID
    token: str
    expires: int
    path: str
