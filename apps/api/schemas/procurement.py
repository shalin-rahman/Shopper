from __future__ import annotations
from decimal import Decimal
from typing import Literal
from uuid import UUID
from datetime import date, datetime
from services.voids import VoidRequest
from pydantic import BaseModel, Field, model_validator

from core.tax_numbers import Bin, Nid, Tin
from schemas.common import Attributes, OptionalText
from schemas.party import PartyDues
from services.packs import check_line
from services.units import QTY_LIMIT, line_money

class DebitNoteOut(BaseModel):
    id: UUID
    note_no: str
    reference_id: UUID | None
    # Filled by the list only.
    po_no: str | None = None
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

class SupplierDetails(BaseModel):
    """The licence, where the supplier is paid, and the shop's own fields.

    On a change, null or empty removes a detail; left out, it stays. Custom fields are replaced as a whole.
    """
    trade_license_no: OptionalText = None
    bank_name: OptionalText = None
    bank_branch: OptionalText = None
    bank_account_name: OptionalText = None
    bank_account_no: OptionalText = None
    bank_routing_no: OptionalText = None
    wallet_type: Literal["bkash", "nagad", "rocket"] | None = None
    wallet_no: OptionalText = None
    attributes: Attributes = Field(default_factory=dict)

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

class SupplierCreate(SupplierBase, SupplierDetails):
    payment_terms_days: int | None = Field(default=None, ge=0, le=3650)

class SupplierUpdate(SupplierDetails):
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

class SupplierOut(PartyDues, SupplierDetails):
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
    """In base units (`qty`, `unit_cost`), or in packs of the product (`pack_id`, `pack_qty`, `pack_cost`)."""
    qty: Decimal | None = Field(default=None, gt=0)
    # As the stock keeps it. A finer cost would make the goods worth something else than the books say.
    unit_cost: Decimal | None = Field(default=None, ge=0, max_digits=18, decimal_places=4)
    pack_id: UUID | None = None
    pack_qty: Decimal | None = Field(default=None, gt=0, lt=QTY_LIMIT)
    pack_cost: Decimal | None = Field(default=None, ge=0, max_digits=18, decimal_places=4)

    @model_validator(mode="after")
    def base_or_pack(self):
        check_line(self, ("qty", "unit_cost"), ("pack_qty", "pack_cost"))
        return self

    def amount(self, decimals: int = 2) -> Decimal:
        """Rounded like it is paid, so that the order can be paid in full."""
        if self.pack_id:
            return line_money(self.pack_qty, self.pack_cost, decimals)
        return line_money(self.qty, self.unit_cost, decimals)

class POLineOut(POLineBase):
    id: UUID
    line_total: Decimal
    # Set on a line bought by pack: qty is then pack_qty * pack_factor.
    pack_id: UUID | None = None
    pack_qty: Decimal | None = None
    pack_factor: Decimal | None = None
    # What arrived so far, in base units.
    received_qty: Decimal = Decimal("0")

    model_config = {"from_attributes": True}

class POCreate(BaseModel):
    supplier_id: UUID
    po_no: str = Field(..., min_length=1, max_length=64)
    lines: list[POLineCreate] = Field(..., min_length=1)

class POEdit(BaseModel):
    """What a draft order can change. A value left out stays as it is."""

    supplier_id: UUID | None = None
    po_no: str | None = Field(default=None, min_length=1, max_length=64)
    lines: list[POLineCreate] | None = Field(default=None, min_length=1)

class ReceiveLine(BaseModel):
    """What arrived of one line of the order, in base units."""
    line_id: UUID
    qty: Decimal = Field(..., gt=0, lt=QTY_LIMIT)
    # The VAT on the supplier's invoice, as a rate or an amount. The amount counts when both are given.
    vat_rate: Decimal | None = Field(default=None, ge=0, le=100, max_digits=5, decimal_places=2)
    vat_amount: Decimal | None = Field(default=None, ge=0, max_digits=14, decimal_places=2)
    batch_no: str | None = Field(default=None, max_length=64)
    expiry_date: date | None = None
    serials: list[str] | None = Field(default=None, max_length=1000)

class POReceive(BaseModel):
    """The supplier's invoice. Without lines, everything that has not arrived yet arrives now."""
    supplier_invoice_no: str | None = Field(default=None, max_length=64)
    supplier_invoice_date: date | None = None
    # Transport and labour on the supplier's invoice, shared over the lines by value.
    other_cost: Decimal = Field(default=Decimal("0"), ge=0, max_digits=14, decimal_places=2)
    lines: list[ReceiveLine] | None = Field(default=None, min_length=1)
    # The same id on a retry, so the goods arrive once.
    request_id: UUID | None = None

    @model_validator(mode="after")
    def each_line_once(self):
        ids = [line.line_id for line in self.lines or []]
        if len(ids) != len(set(ids)):
            raise ValueError("A line of the order is given twice")
        return self

class POOut(BaseModel):
    # Filled by the lists only.
    supplier_en: str | None = None
    supplier_bn: str | None = None
    id: UUID
    tenant_id: UUID
    supplier_id: UUID
    po_no: str
    status: str
    total_amount: Decimal
    amount_paid: Decimal
    balance_due: Decimal
    # What is owed for the goods that arrived, only while the rest is still to come.
    received_total: Decimal | None = None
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
    bank_account_id: UUID | None = None
    ref_no: str | None = None
    # Without an order, more than the shop owes this supplier is only taken as an advance.
    is_advance: bool = False
    # The same id on a retry, so it counts once.
    request_id: UUID | None = None

class SupplierPaymentEdit(VoidRequest):
    amount: Decimal | None = Field(default=None, gt=0, max_digits=18, decimal_places=2)
    payment_method: Literal["cash", "bank", "check", "bkash", "nagad", "rocket"] | None = None
    bank_account_id: UUID | None = None
    payment_no: str | None = Field(default=None, min_length=1, max_length=64)
    ref_no: str | None = None

class SupplierPaymentOut(BaseModel):
    # Filled by the lists only.
    supplier_en: str | None = None
    supplier_bn: str | None = None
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
    voided_at: datetime | None = None
    void_reason: str | None = None
    voided_by_name: str | None = None
    replaces_id: UUID | None = None
    # Filled by the list only: what this row replaced, newest first.
    earlier: list["SupplierPaymentOut"] = []

    model_config = {"from_attributes": True}
