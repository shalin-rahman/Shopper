"""Answers of the platform owner's reports (U16).

The only amount of a shop is its net sales per month, and only once the shop agreed to the terms (V12).
"""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel


class ShopMonth(BaseModel):
    month: str
    new: int = 0
    suspended: int = 0
    deleted: int = 0


class ShopsReport(BaseModel):
    statuses: dict[str, int]
    months: list[ShopMonth]


class IncomeRow(BaseModel):
    month: str
    plan: str | None
    amount: Decimal


class TrialRow(BaseModel):
    code: str
    name: str
    ends_on: date


class PastDueRow(BaseModel):
    code: str
    name: str
    days_overdue: int | None
    suspends_on: date | None


class BillingReport(BaseModel):
    income: list[IncomeRow]
    expected_monthly: Decimal
    trials_ending: list[TrialRow]
    past_due: list[PastDueRow]


class SalesMonth(BaseModel):
    month: str
    amount: Decimal


class ActivityRow(BaseModel):
    tenant_id: UUID
    code: str
    name: str
    status: str
    database: str
    available: bool = True
    last_sale: date | None = None
    invoices_30d: int | None = None
    active_staff: int | None = None
    branches: int | None = None
    products: int | None = None
    agreed: bool = False
    # Null: the shop has not agreed, or its database did not answer.
    sales: list[SalesMonth] | None = None


class ActivityReport(BaseModel):
    sales_months: list[str]
    shops: list[ActivityRow]


class ChangeRow(BaseModel):
    at: datetime
    code: str | None
    from_status: str | None
    to_status: str
    by: str | None


class ChangesReport(BaseModel):
    changes: list[ChangeRow]
