from __future__ import annotations
from datetime import date
from decimal import Decimal
from typing import Literal
from uuid import UUID
from pydantic import BaseModel, Field, field_validator, model_validator

from core.clock import shop_today

# Cash, bank, wallet, card clearing and the owner's money. Every other account follows its own records.
TransferAccount = Literal["1000", "1001", "1002", "1003", "3000"]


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


class ExpenseCreate(BaseModel):
    category_id: UUID
    amount: Decimal = Field(gt=0, max_digits=18, decimal_places=2)
    description: str | None = Field(default=None, max_length=500)
    payment_method: Literal["cash", "bank", "check", "bkash", "nagad", "rocket", "card"] = "cash"
    # Left out, it is today.
    expense_date: date | None = None
    # The same id on a retry, so it counts once.
    request_id: UUID | None = None

    @field_validator("expense_date")
    @classmethod
    def _not_in_the_future(cls, value: date | None) -> date | None:
        if value and value > shop_today():
            raise ValueError("The date is in the future")
        return value


class StaffCreate(BaseModel):
    username: str = Field(min_length=3, max_length=50, pattern=r"^[A-Za-z0-9._-]+$")
    password: str = Field(min_length=8, max_length=128)
    full_name: str | None = Field(default=None, max_length=120)
    role: Literal["cashier", "accountant", "manager", "admin"] = "cashier"
    branch_id: UUID | None = None


class StaffUpdate(BaseModel):
    full_name: str | None = Field(default=None, max_length=120)
    role: Literal["cashier", "accountant", "manager", "admin"] | None = None
    is_active: bool | None = None
    password: str | None = Field(default=None, min_length=8, max_length=128)
    branch_id: UUID | None = None
