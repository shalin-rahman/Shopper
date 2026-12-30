"""Pydantic schemas — split by domain, re-exported for backwards compatibility."""
from schemas.common import parse_date, FormattedDate
from schemas.product import ProductBase, ProductCreate, ProductUpdate, ProductOut, LabelItem, LabelRequest, VariantRequest, VariantResult, CategoryCreate, CategoryOut, BrandOut, PackCreate, PackUpdate, PackOut
from schemas.customer import (
    CustomerBase, CustomerCreate, CustomerUpdate, CustomerOut,
    CustomerCollectionCreate, CustomerCollectionOut, CollectionApply,
)
from schemas.party import OpeningDueSet, StatementOut
from schemas.invoice import (
    InvoiceLineBase, InvoiceLineCreate, InvoiceLineOut,
    InvoiceCreate, InvoiceOut, SalesReturnCreate, SalesReturnLineCreate, CreditNoteOut,
    InvoiceBuyerUpdate, InvoiceIssue, InvoicePaymentCreate, InvoiceRefundCreate, ReturnRefund,
    CheckoutLinkOut,
)
from schemas.payment import PaymentGateway, PaymentCreate, PaymentOut, PaymentRefundCreate, PaymentReviewOut, PaymentReviewResolve
from schemas.report import (
    InventoryAgingBucket, InventoryAgingItem, InventoryAgingReportOut,
    StockValuationItem, StockValuationReportOut,
    VatRegisterLineOut, VatRegisterReportOut, PurchaseSaleBookOut, BusinessAnalyticsOut,
    MethodMoneyOut, SalesSummaryOut, SalesByDayOut, SalesTotalsOut, SalesBreakdownOut, DueAgesOut,
    TrialBalanceOut, ProfitLossOut, BalanceSheetOut, LedgerViewOut,
)
from schemas.storefront import StorefrontProductOut, StorefrontProductListResponse
from schemas.tenant import TenantSettingsOut, TenantSettingsInternalOut, TenantSettingsUpdate, TermsAccept, TermsVersion
from schemas.procurement import (
    DebitNoteOut, PurchaseReturnCreate,
    SupplierBase, SupplierCreate, SupplierUpdate, SupplierOut,
    POLineBase, POLineCreate, POLineOut, POCreate, POOut,
    SupplierPaymentCreate, SupplierPaymentOut, POEdit, SupplierPaymentEdit, ReceiveLine, POReceive,
)
from schemas.admin_ops import AccountOpeningSet, AccountTransferCreate, AccountTransferEdit, BankAccountCreate, BankAccountUpdate, ExpenseCreate, StaffCreate, StaffUpdate

__all__ = [
    "parse_date", "FormattedDate", "BankAccountCreate", "BankAccountUpdate",
    "ProductBase", "ProductCreate", "ProductUpdate", "ProductOut", "LabelItem", "LabelRequest", "VariantRequest", "VariantResult", "CategoryCreate", "CategoryOut", "BrandOut", "PackCreate", "PackUpdate", "PackOut",
    "CustomerBase", "CustomerCreate", "CustomerUpdate", "CustomerOut",
    "CustomerCollectionCreate", "CustomerCollectionOut", "CollectionApply",
    "OpeningDueSet", "StatementOut",
    "InvoiceLineBase", "InvoiceLineCreate", "InvoiceLineOut",
    "InvoiceCreate", "InvoiceOut", "SalesReturnCreate", "SalesReturnLineCreate", "CreditNoteOut",
    "InvoiceBuyerUpdate", "InvoiceIssue", "InvoicePaymentCreate", "InvoiceRefundCreate", "ReturnRefund",
    "CheckoutLinkOut",
    "PaymentGateway", "PaymentCreate", "PaymentOut", "PaymentRefundCreate", "PaymentReviewOut", "PaymentReviewResolve",
    "InventoryAgingBucket", "InventoryAgingItem", "InventoryAgingReportOut",
    "StockValuationItem", "StockValuationReportOut",
    "VatRegisterLineOut", "VatRegisterReportOut", "PurchaseSaleBookOut", "BusinessAnalyticsOut",
    "MethodMoneyOut", "SalesSummaryOut", "SalesByDayOut", "SalesTotalsOut", "SalesBreakdownOut", "DueAgesOut",
    "TrialBalanceOut", "ProfitLossOut", "BalanceSheetOut", "LedgerViewOut",
    "StorefrontProductOut", "StorefrontProductListResponse",
    "TenantSettingsOut", "TenantSettingsInternalOut", "TenantSettingsUpdate", "TermsAccept", "TermsVersion",
    "DebitNoteOut", "PurchaseReturnCreate",
    "SupplierBase", "SupplierCreate", "SupplierUpdate", "SupplierOut",
    "POLineBase", "POLineCreate", "POLineOut", "POCreate", "POOut", "ReceiveLine", "POReceive",
    "SupplierPaymentCreate", "SupplierPaymentOut", "POEdit", "SupplierPaymentEdit",
    "AccountOpeningSet", "AccountTransferCreate", "AccountTransferEdit", "ExpenseCreate", "StaffCreate", "StaffUpdate",
]
