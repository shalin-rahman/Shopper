"""Answers of the platform owner's reports (U16). No field carries anything a shop sold, bought or holds."""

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


class ActivityReport(BaseModel):
    shops: list[ActivityRow]


class ChangeRow(BaseModel):
    at: datetime
    code: str | None
    from_status: str | None
    to_status: str
    by: str | None


class ChangesReport(BaseModel):
    changes: list[ChangeRow]
