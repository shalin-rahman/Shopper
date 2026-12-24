from __future__ import annotations
from decimal import Decimal
from typing import Literal
from pydantic import BaseModel
from schemas.common import FormattedDate

InventoryAgingBucket = Literal["0_30", "31_60", "61_90", "90_plus"]

class InventoryAgingItem(BaseModel):
    sku: str
    name_en: str
    name_bn: str
    unit: str
    sell_price: Decimal | None = None
    reference_date: FormattedDate
    days_idle: int
    bucket: InventoryAgingBucket

class InventoryAgingReportOut(BaseModel):
    as_of: FormattedDate
    items: list[InventoryAgingItem]
    summary: dict[str, int]

class StockValuationItem(BaseModel):
    sku: str
    name_en: str
    name_bn: str
    stock_quantity: Decimal
    wac_cost: Decimal
    total_value: Decimal

class StockValuationReportOut(BaseModel):
    total_inventory_value: Decimal
    items: list[StockValuationItem]

class VatRegisterLineOut(BaseModel):
    invoice_no: str
    invoice_date: FormattedDate
    buyer_name_en: str | None
    # Only the 6.10 report fills these. No number there means it is still missing.
    buyer_address: str | None = None
    buyer_number: str | None = None
    qty: Decimal
    taxable_value: Decimal
    vat_amount: Decimal
    discount_amount: Decimal = Decimal("0")
    total_amount: Decimal

class VatRegisterReportOut(BaseModel):
    start_date: FormattedDate
    end_date: FormattedDate
    total_taxable_value: Decimal
    total_vat_amount: Decimal
    total_discount_amount: Decimal = Decimal("0")
    lines: list[VatRegisterLineOut]

class MethodMoneyOut(BaseModel):
    payment_method: str
    received: Decimal
    refunded: Decimal

class SalesSummaryOut(BaseModel):
    date_from: FormattedDate
    date_to: FormattedDate
    sales_count: int
    # What was sold, before returns.
    sales_total: Decimal
    returns_count: int
    returns_total: Decimal
    # What is still owed today on the sales of these dates.
    due_created: Decimal
    collected: list[MethodMoneyOut]
    # The stock held now, at what it cost.
    stock_value: Decimal

class SalesTotalsOut(BaseModel):
    sales_count: int
    # What was sold, before returns.
    sales_total: Decimal
    returns_total: Decimal
    net_total: Decimal
    # The VAT in the net amount.
    vat_total: Decimal
    received: Decimal
    refunded: Decimal
    # What is still owed today on the sales of the day.
    due_created: Decimal

class SalesDayOut(SalesTotalsOut):
    day: FormattedDate

class SalesByDayOut(BaseModel):
    date_from: FormattedDate
    date_to: FormattedDate
    days: list[SalesDayOut]
    totals: SalesTotalsOut

class BusinessAnalyticsOut(BaseModel):
    inventory_turnover_ratio: Decimal
    average_inventory_value: Decimal
    cogs_annualized: Decimal
    eoq_recommendations: list[dict] # List of {sku: str, eoq: float}
