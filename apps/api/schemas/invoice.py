from __future__ import annotations
from decimal import ROUND_HALF_UP, Decimal
from uuid import UUID
from datetime import datetime
from schemas.common import OptionalText
from pydantic import BaseModel, Field, computed_field, model_validator

from core.tax_numbers import HIGH_VALUE, Bin, Nid, Tin
from schemas.customer import CounterMethod, CustomerBase
from services.packs import check_line
from services.units import QTY_LIMIT, line_money

class InvoiceLineBase(BaseModel):
    product_id: UUID | None = None
    description: str = Field(..., min_length=1)
    qty: Decimal = Field(..., gt=0)
    unit_price: Decimal = Field(..., ge=0)
    vat_rate_pct: Decimal = Field(default=Decimal("0"), ge=0)

class InvoiceLineCreate(InvoiceLineBase):
    """In base units (`qty`, `unit_price`), or in packs of the product (`pack_id`, `pack_qty`, `pack_price`)."""
    qty: Decimal | None = Field(default=None, gt=0)
    unit_price: Decimal | None = Field(default=None, ge=0)
    pack_id: UUID | None = None
    pack_qty: Decimal | None = Field(default=None, gt=0, lt=QTY_LIMIT)
    pack_price: Decimal | None = Field(default=None, ge=0)
    # For a product marked as having serial numbers. A draft may be saved without them.
    serials: list[str] | None = Field(default=None, max_length=1000)

    @model_validator(mode="after")
    def base_or_pack(self):
        if self.pack_id and not self.product_id:
            raise ValueError("A pack needs its product")
        check_line(self, ("qty", "unit_price"), ("pack_qty", "pack_price"))
        return self

    def amount(self, decimals: int = 2) -> Decimal:
        """Before VAT."""
        if self.pack_id:
            return line_money(self.pack_qty, self.pack_price, decimals)
        return line_money(self.qty, self.unit_price, decimals)

class InvoiceLineOut(InvoiceLineBase):
    id: UUID
    vat_amount: Decimal
    line_total: Decimal
    # Set on a line sold by pack: qty is then pack_qty * pack_factor.
    pack_id: UUID | None = None
    pack_qty: Decimal | None = None
    pack_factor: Decimal | None = None
    serials: list[str] | None = None
    # Pieces sold without their number, for example at a till.
    serials_missing: int = 0
    # The product has serial numbers. Filled in when one invoice is read.
    has_serials: bool = False

    model_config = {"from_attributes": True}

class InvoiceCreate(BaseModel):
    customer_id: UUID | None = None
    customer_data: CustomerBase | None = None # Smart inline saving
    invoice_no: str = Field(default="", max_length=128)  # blank: the server numbers it
    lines: list[InvoiceLineCreate] = Field(..., min_length=1)
    discount: Decimal = Field(default=Decimal("0"), ge=0)
    notes: str | None = None
    # Left out: the customer's delivery address and the shop's usual terms.
    delivery_address: OptionalText = None
    delivered_by: OptionalText = None
    salesperson_id: UUID | None = None
    terms: OptionalText = None
    # Sending it again returns the draft it made the first time.
    request_id: UUID | None = None

class InvoiceOut(BaseModel):
    id: UUID
    tenant_id: UUID
    branch_id: UUID | None = None
    customer_id: UUID | None
    invoice_no: str
    # The customer's name now; only the list fills it in.
    customer_name: str | None = None
    # The buyer as printed: copied from the customer at issue, or what the till took down.
    buyer_name_en: str | None = None
    phone: str | None = None
    buyer_address_en: str | None = None
    buyer_bin: str | None = None
    buyer_nid: str | None = None
    buyer_tin: str | None = None
    subtotal: Decimal
    discount: Decimal = Decimal("0")
    total_vat: Decimal
    # What rounding the bill added to the total; below 0 when it took off.
    rounding: Decimal = Decimal("0")
    total_amount: Decimal
    amount_paid: Decimal
    balance_due: Decimal
    # Money held on a draft, not yet part of amount_paid.
    advance_held: Decimal = Decimal("0")
    status: str
    # What the customer owed before the shop used Shopper. Not a sale.
    is_opening: bool = False
    # The cancelled invoice this one was made to correct.
    replaces_id: UUID | None = None
    replaces_no: str | None = None
    # The invoice made to correct this one.
    replaced_by_id: UUID | None = None
    replaced_by_no: str | None = None
    # Left the customer owing more than their limit: allowed by a manager, or sold at a till.
    over_credit_limit: bool = False
    notes: str | None
    delivery_address: str | None = None
    delivered_by: str | None = None
    salesperson_id: UUID | None = None
    terms: str | None = None
    # The unit prices were typed with VAT inside; the amounts here are still before VAT, plus VAT.
    prices_include_vat: bool = False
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

    @computed_field
    @property
    def buyer_number_missing(self) -> bool:
        """A sale that Mushak 6.10 lists, without the buyer's number (services/buyer.py has the SQL)."""
        return (
            self.total_amount >= HIGH_VALUE
            and not self.is_opening
            and self.status not in ("draft", "cancelled")
            and not (self.buyer_bin or self.buyer_nid or self.buyer_tin)
        )

class InvoiceBuyerUpdate(BaseModel):
    """The buyer of a sale made without a number, or a correction. An empty name or address keeps the stored one."""
    name: str | None = Field(default=None, max_length=200)
    address: str | None = Field(default=None, max_length=500)
    bin: Bin = None
    nid: Nid = None
    tin: Tin = None

    @model_validator(mode="after")
    def has_a_number(self):
        if not (self.bin or self.nid or self.tin):
            raise ValueError("Enter a BIN, NID or TIN")
        return self

class InvoicePaymentCreate(BaseModel):
    amount: Decimal = Field(..., gt=0, max_digits=18, decimal_places=2)
    payment_method: CounterMethod
    bank_account_id: UUID | None = None
    reference_no: str | None = Field(default=None, max_length=128)
    request_id: UUID

class InvoiceIssue(BaseModel):
    # Money taken now. The invoice and its payment are saved together or not at all.
    payment: InvoicePaymentCreate | None = None
    # A manager lets the customer owe more than their limit.
    over_limit: bool = False
    # By invoice line, for lines the draft was saved without (an accepted quotation).
    serials: dict[UUID, list[str]] | None = None

class ReturnRefund(BaseModel):
    payment_method: CounterMethod
    bank_account_id: UUID | None = None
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
    """In base units, also for goods sold by pack."""
    product_id: UUID
    qty: Decimal = Field(..., gt=0)
    # Which line, when the product is on the invoice more than once: a piece from a box costs less.
    # Left out, goods sold by piece go back before goods from a pack.
    invoice_line_id: UUID | None = None
    # The pieces that come back. Needed when the customer keeps others of the same line.
    serials: list[str] | None = Field(default=None, max_length=1000)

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
