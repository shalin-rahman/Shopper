from __future__ import annotations
from datetime import date
from decimal import Decimal
from typing import Annotated, Any, Literal
from uuid import UUID
from pydantic import BaseModel, Field, field_validator, model_validator

from core.clock import shop_today
from services.voids import VoidRequest

# Cash, banks (1001, then 1011 to 1099), wallet, card clearing and the owner's money. Every other
# account follows its own records.
TransferAccount = Annotated[str, Field(pattern=r"^(100[0-3]|10[1-9]\d|3000)$")]


class AccountTransferCreate(BaseModel):
    from_account_code: TransferAccount
    to_account_code: TransferAccount
    amount: Decimal = Field(gt=0, max_digits=18, decimal_places=2)
    description: str | None = Field(default=None, max_length=500)
    # The same id on a retry, so it counts once.
    request_id: UUID | None = None

    @model_validator(mode="after")
    def _different(self):
        if self.from_account_code == self.to_account_code:
            raise ValueError("from and to accounts must differ")
        return self


class AccountTransferEdit(VoidRequest):
    from_account_code: TransferAccount | None = None
    to_account_code: TransferAccount | None = None
    amount: Decimal | None = Field(default=None, gt=0, max_digits=18, decimal_places=2)
    description: str | None = Field(default=None, max_length=500)


class BankAccountCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    bank_name: str | None = Field(default=None, max_length=80)
    account_no: str | None = Field(default=None, max_length=40)

    @field_validator("name", "bank_name", "account_no")
    @classmethod
    def _trimmed(cls, value: str | None, info) -> str | None:
        value = (value or "").strip() or None
        if info.field_name == "name" and not value:
            raise ValueError("Give the account a name")
        return value


class BankAccountUpdate(BankAccountCreate):
    """The whole account. `is_default` only moves the default here; it is never taken away."""

    is_default: bool = False
    is_active: bool = True


class AccountOpeningSet(BaseModel):
    """The money the whole shop has at the end of `as_of`. An amount left out stays as it is."""

    cash: Decimal | None = Field(default=None, ge=0, max_digits=18, decimal_places=2)
    bank: Decimal | None = Field(default=None, ge=0, max_digits=18, decimal_places=2)
    wallet: Decimal | None = Field(default=None, ge=0, max_digits=18, decimal_places=2)
    # Left out, it is today.
    as_of: date | None = None

    @field_validator("as_of")
    @classmethod
    def _not_in_the_future(cls, value: date | None) -> date | None:
        if value and value > shop_today():
            raise ValueError("The date is in the future")
        return value

    @model_validator(mode="after")
    def _something_to_set(self):
        if self.cash is None and self.bank is None and self.wallet is None:
            raise ValueError("Enter cash, bank or wallet")
        return self


class ExpenseCreate(BaseModel):
    category_id: UUID
    amount: Decimal = Field(gt=0, max_digits=18, decimal_places=2)
    description: str | None = Field(default=None, max_length=500)
    payment_method: Literal["cash", "bank", "check", "bkash", "nagad", "rocket", "card"] = "cash"
    bank_account_id: UUID | None = None
    # Left out, it is today.
    expense_date: date | None = None
    # The same id on a retry, so it counts once.
    request_id: UUID | None = None
    payee: str | None = Field(default=None, max_length=120)
    # The number on their bill.
    reference_no: str | None = Field(default=None, max_length=60)

    @field_validator("description", "payee", "reference_no")
    @classmethod
    def _trimmed(cls, value: str | None) -> str | None:
        return (value or "").strip() or None

    @field_validator("expense_date")
    @classmethod
    def _not_in_the_future(cls, value: date | None) -> date | None:
        if value and value > shop_today():
            raise ValueError("The date is in the future")
        return value


class ExpenseTemplateIn(BaseModel):
    category_id: UUID
    amount: Decimal = Field(gt=0, max_digits=18, decimal_places=2)
    payee: str | None = Field(default=None, max_length=120)
    method: Literal["cash", "bank", "check", "bkash", "nagad", "rocket", "card"] = "cash"
    # 29 to 31 falls on the last day of a shorter month.
    day_of_month: int = Field(ge=1, le=31)
    is_active: bool = True

    @field_validator("payee")
    @classmethod
    def _trimmed(cls, value: str | None) -> str | None:
        return (value or "").strip() or None


class ExpenseTemplateRecord(BaseModel):
    # Left out, it is the template's amount.
    amount: Decimal | None = Field(default=None, gt=0, max_digits=18, decimal_places=2)
    bank_account_id: UUID | None = None


class ExpenseCategoryTotal(BaseModel):
    category_id: UUID
    name_en: str
    name_bn: str
    total: Decimal


class ExpenseListOut(BaseModel):
    items: list[dict[str, Any]]
    # Sums of every expense in the range, not only of this page.
    total: Decimal
    by_category: list[ExpenseCategoryTotal]


class StaffDetails(BaseModel):
    phone: str | None = Field(default=None, max_length=30)
    email: str | None = Field(default=None, max_length=120)
    address: str | None = Field(default=None, max_length=300)
    joined_on: date | None = None
    emergency_contact: str | None = Field(default=None, max_length=120)
    monthly_salary: Decimal | None = Field(default=None, ge=0, max_digits=14, decimal_places=2)

    @field_validator("phone", "email", "address", "emergency_contact")
    @classmethod
    def _trimmed(cls, value: str | None) -> str | None:
        return (value or "").strip() or None


class StaffCreate(StaffDetails):
    username: str = Field(min_length=3, max_length=50, pattern=r"^[A-Za-z0-9._-]+$")
    password: str = Field(min_length=8, max_length=128)
    full_name: str | None = Field(default=None, max_length=120)
    role: Literal["cashier", "accountant", "manager", "admin"] = "cashier"
    branch_id: UUID | None = None


class StaffUpdate(StaffDetails):
    full_name: str | None = Field(default=None, max_length=120)
    role: Literal["cashier", "accountant", "manager", "admin"] | None = None
    is_active: bool | None = None
    password: str | None = Field(default=None, min_length=8, max_length=128)
    branch_id: UUID | None = None


class StaffPaymentCreate(BaseModel):
    amount: Decimal = Field(gt=0, max_digits=18, decimal_places=2)
    pay_kind: Literal["salary", "advance"]
    # Any day of the month the pay is for.
    pay_month: date
    payment_method: Literal["cash", "bank", "check", "bkash", "nagad", "rocket", "card"] = "cash"
    bank_account_id: UUID | None = None
    # Left out, it is today.
    expense_date: date | None = None
    request_id: UUID

    @field_validator("pay_month")
    @classmethod
    def _first_of_the_month(cls, value: date) -> date:
        return value.replace(day=1)

    @field_validator("expense_date")
    @classmethod
    def _not_in_the_future(cls, value: date | None) -> date | None:
        if value and value > shop_today():
            raise ValueError("The date is in the future")
        return value


class StaffPayLine(BaseModel):
    staff_id: UUID
    full_name: str
    monthly_salary: Decimal | None
    paid: Decimal
    # Below zero when more was paid than the salary; empty without a salary.
    left: Decimal | None


class StaffPayOut(BaseModel):
    month: date
    items: list[StaffPayLine]
