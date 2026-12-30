from __future__ import annotations
from decimal import Decimal
from typing import Literal
from uuid import UUID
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
    # What is left of the stock, by the age of the cost layer it is in.
    qty_0_30: Decimal = Decimal("0")
    qty_31_60: Decimal = Decimal("0")
    qty_61_90: Decimal = Decimal("0")
    qty_90_plus: Decimal = Decimal("0")
    days_since_sale: int | None = None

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
    # False on a purchase whose VAT nobody entered: its VAT shows what is known, never a guess.
    vat_entered: bool = True

class VatRegisterReportOut(BaseModel):
    start_date: FormattedDate
    end_date: FormattedDate
    total_taxable_value: Decimal
    total_vat_amount: Decimal
    total_discount_amount: Decimal = Decimal("0")
    lines: list[VatRegisterLineOut]
    # Part A of 6.10: the large purchases. The totals above are of `lines` only.
    purchases: list[VatRegisterLineOut] = []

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
    # Sales that left a customer above their credit limit.
    over_limit_count: int
    review_count: int
    collected: list[MethodMoneyOut]
    # The stock held now, at what it cost.
    stock_value: Decimal
    # The shop's choice: sales_total is after returns.
    after_returns: bool = False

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
    # As in the books: without VAT, on the day of the sale, return or cancellation.
    net_sales: Decimal
    cost: Decimal
    profit: Decimal

class SalesDayOut(SalesTotalsOut):
    day: FormattedDate

class SalesByDayOut(BaseModel):
    date_from: FormattedDate
    date_to: FormattedDate
    days: list[SalesDayOut]
    totals: SalesTotalsOut
    after_returns: bool = False

class SalesFiguresOut(BaseModel):
    # Sold less returned and cancelled. Null by payment method, where a bill is shared by money.
    quantity: Decimal | None
    net_sales: Decimal
    vat: Decimal
    cost: Decimal
    profit: Decimal
    # The net value of the goods returned.
    returns: Decimal
    # Net sales, with the returns added back unless the shop shows sales after them.
    sales: Decimal = Decimal("0")

class SalesGroupOut(SalesFiguresOut):
    # Null: no product, category, brand or known cashier.
    key: str | None
    name: str | None
    name_bn: str | None

class SalesBreakdownOut(BaseModel):
    by: str
    date_from: FormattedDate
    date_to: FormattedDate
    rows: list[SalesGroupOut]
    totals: SalesFiguresOut
    after_returns: bool = False

class DueAgeTotalsOut(BaseModel):
    d0_30: Decimal
    d31_60: Decimal
    d61_90: Decimal
    d90_plus: Decimal
    total: Decimal

class DueAgeRowOut(DueAgeTotalsOut):
    customer_id: str
    name: str
    name_bn: str | None
    phone: str | None

class DueAgesOut(BaseModel):
    as_of: FormattedDate
    rows: list[DueAgeRowOut]
    totals: DueAgeTotalsOut

class BookAccount(BaseModel):
    code: str
    name_en: str
    name_bn: str

class TrialBalanceTotals(BaseModel):
    # Before the first day, as debit less credit.
    opening: Decimal
    debit: Decimal
    credit: Decimal
    # One of the two is zero, except in the totals.
    closing_debit: Decimal
    closing_credit: Decimal

class TrialBalanceLine(TrialBalanceTotals, BookAccount):
    pass

class TrialBalanceOut(BaseModel):
    date_from: FormattedDate
    date_to: FormattedDate
    accounts: list[TrialBalanceLine]
    totals: TrialBalanceTotals

class ExpenseLineOut(BaseModel):
    # Empty for ledger lines without an expense record.
    category_id: UUID | None
    name_en: str | None
    name_bn: str | None
    amount: Decimal

class ProfitLossOut(BaseModel):
    date_from: FormattedDate
    date_to: FormattedDate
    # Without VAT, less returns, with the rounding of the bills.
    sales: Decimal
    cost_of_goods: Decimal
    gross_profit: Decimal
    expenses: list[ExpenseLineOut]
    expenses_total: Decimal
    # Below zero when more stock was found than lost.
    stock_loss: Decimal
    net_profit: Decimal

class BalanceSheetLine(BookAccount):
    amount: Decimal

class BalanceSheetOut(BaseModel):
    date_from: FormattedDate
    date_to: FormattedDate
    assets: list[BalanceSheetLine]
    liabilities: list[BalanceSheetLine]
    equity: list[BalanceSheetLine]
    # Before date_from, and from date_from to date_to. Both are part of total_equity.
    earlier_profit: Decimal
    period_profit: Decimal
    total_assets: Decimal
    total_liabilities: Decimal
    total_equity: Decimal

class LedgerLineOut(BaseModel):
    entry_date: FormattedDate
    reference_type: str | None
    reference_id: UUID | None
    description: str | None
    # The invoice or other paper number, and the customer or supplier.
    document_no: str | None = None
    party: str | None = None
    debit: Decimal
    credit: Decimal
    # After this line.
    balance: Decimal

class LedgerViewOut(BaseModel):
    date_from: FormattedDate
    date_to: FormattedDate
    account_code: str
    name_en: str
    name_bn: str
    opening: Decimal
    # The sums of all lines of the dates, not only of this page.
    debit: Decimal
    credit: Decimal
    closing: Decimal
    line_count: int
    lines: list[LedgerLineOut]

class BusinessAnalyticsOut(BaseModel):
    inventory_turnover_ratio: Decimal
    average_inventory_value: Decimal
    cogs_annualized: Decimal
    eoq_recommendations: list[dict] # List of {sku: str, eoq: float}


class PurchaseSaleLineOut(BaseModel):
    """One row of Mushak 6.2.1: a product, what one paper bought or sold of it, and what is left."""

    product_name: str
    unit: str
    date: FormattedDate
    opening_qty: Decimal
    opening_value: Decimal
    purchase_qty: Decimal | None = None
    purchase_value: Decimal | None = None
    total_qty: Decimal
    total_value: Decimal
    seller_name: str | None = None
    seller_address: str | None = None
    seller_number: str | None = None
    purchase_invoice_no: str | None = None
    purchase_invoice_date: FormattedDate | None = None
    description: str | None = None
    sold_qty: Decimal | None = None
    taxable_value: Decimal | None = None
    vat_amount: Decimal | None = None
    buyer_name: str | None = None
    buyer_address: str | None = None
    buyer_number: str | None = None
    sales_invoice_no: str | None = None
    sales_invoice_date: FormattedDate | None = None
    closing_qty: Decimal
    closing_value: Decimal
    remarks: str | None = None


class PurchaseSaleBookOut(BaseModel):
    start_date: FormattedDate
    end_date: FormattedDate
    lines: list[PurchaseSaleLineOut]
