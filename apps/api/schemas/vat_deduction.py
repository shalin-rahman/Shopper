"""VAT deducted at source from a supplier, and its Mushak 6.6 certificate (D55)."""
from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, Field, StringConstraints, model_validator

from core.clock import fiscal_year
from schemas.common import OptionalText
from schemas.procurement import SupplierPaymentCreate

InvoiceNo = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=64)]
Money = Annotated[Decimal, Field(gt=0, max_digits=18, decimal_places=2)]
DepositMethod = Literal["return_adjustment", "treasury_challan", "book_transfer"]


class VatDeductionPayment(SupplierPaymentCreate):
    """The deduction as a supplier payment. Not a method that the payment form may send."""

    payment_method: Literal["vat_deducted"] = "vat_deducted"  # type: ignore[assignment]


class DeductedInvoice(BaseModel):
    """One Mushak 6.3 of the supplier."""

    invoice_no: InvoiceNo
    invoice_date: date
    # With VAT, as the form asks.
    value: Money
    vat: Money
    deducted: Money

    @model_validator(mode="after")
    def _in_order(self):
        if self.vat >= self.value:
            raise ValueError("The value includes VAT, so it must be more than the VAT")
        if self.deducted > self.vat:
            raise ValueError("The deducted VAT cannot be more than the VAT of the invoice")
        return self


class VatDeductionCreate(BaseModel):
    request_id: UUID
    supplier_id: UUID
    po_id: UUID | None = None
    lines: list[DeductedInvoice] = Field(..., min_length=1, max_length=50)

    @model_validator(mode="after")
    def _each_invoice_once(self):
        # An invoice number comes back in a later fiscal year.
        seen = {(line.invoice_no.lower(), fiscal_year(line.invoice_date)) for line in self.lines}
        if len(seen) != len(self.lines):
            raise ValueError("The same invoice is in the list twice")
        return self


class CertificateIssue(BaseModel):
    """How the deducted VAT reached the treasury. The certificate may not be given before that."""

    deposit_method: DepositMethod
    deposited_on: date
    deposit_ref: OptionalText = None

    @model_validator(mode="after")
    def _with_its_paper(self):
        if self.deposit_method != "return_adjustment" and not self.deposit_ref:
            raise ValueError("Enter the number of the challan or transfer")
        return self


class VatDeductionOut(BaseModel):
    id: UUID
    payment_id: UUID
    payment_no: str
    supplier_id: UUID
    supplier_name_en: str | None
    supplier_name_bn: str | None
    supplier_bin: str
    po_id: UUID | None
    po_no: str | None
    branch_id: UUID | None
    deducted_on: date
    lines: list[DeductedInvoice]
    total_value: Decimal
    total_vat: Decimal
    total_deducted: Decimal
    certificate_no: str | None
    issued_on: date | None
    deposit_method: DepositMethod | None
    deposit_ref: str | None
    deposited_on: date | None
    cancelled: bool
    created_at: datetime


class VatDeductionTotals(BaseModel):
    """Without the cancelled ones."""

    total_value: Decimal
    total_vat: Decimal
    total_deducted: Decimal
    # Deducted, but no certificate yet.
    waiting: int


class VatDeductionPage(BaseModel):
    items: list[VatDeductionOut]
    total: int
    page: int
    page_size: int
    totals: VatDeductionTotals


class DeductionCandidate(BaseModel):
    """An arrival of goods with VAT on the supplier's invoice."""

    receipt_id: UUID
    po_id: UUID
    po_no: str
    invoice_no: str | None
    invoice_date: date
    value: Decimal
    vat: Decimal
    already_deducted: Decimal
