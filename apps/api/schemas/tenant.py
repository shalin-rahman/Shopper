from __future__ import annotations
from datetime import datetime
from decimal import Decimal
from typing import Annotated, Any, Literal
from uuid import UUID
from pydantic import BaseModel, Field, StringConstraints, field_validator

from core.tax_numbers import HIGH_VALUE

VatForm = Literal["6.1", "6.2.1", "6.5", "6.10"]
AddressOn63 = Literal["registered_branch", "registered", "branch"]

class TenantSettingsOut(BaseModel):
    tenant_id: UUID
    theme_id: str
    default_language: str
    logo_url: str | None
    legal_title_en: str | None
    legal_title_bn: str | None
    bin: str | None
    default_vat_rate_pct: Decimal
    module_access: dict[str, Any]
    address_en: str | None = None
    address_bn: str | None = None
    phone: str | None = None
    email: str | None = None
    website: str | None = None
    tin: str | None = None
    trade_license_no: str | None = None
    invoice_footer_en: str | None = None
    invoice_footer_bn: str | None = None
    invoice_terms: str | None = None
    bank_name: str | None = None
    bank_branch: str | None = None
    bank_account_name: str | None = None
    bank_account_no: str | None = None
    bank_routing_no: str | None = None
    pay_bkash_no: str | None = None
    pay_nagad_no: str | None = None
    pay_rocket_no: str | None = None
    bangla_qr: str | None = None
    # The gateway account names are for the admin only; null for everyone else.
    sslcommerz_store_id: str | None = None
    bkash_app_key: str | None = None
    bkash_username: str | None = None
    nagad_merchant_id: str | None = None
    nagad_public_key: str | None = None
    # The gateway secrets are never sent back, only whether each is saved.
    sslcommerz_store_password_set: bool = False
    bkash_app_secret_set: bool = False
    bkash_password_set: bool = False
    nagad_private_key_set: bool = False
    # What a customer without a limit of their own may owe. Null: no limit.
    default_credit_limit: Decimal | None = None
    # How many decimals a line and a bill total keep. VAT always keeps 2.
    sale_line_decimals: int = 2
    purchase_line_decimals: int = 2
    bill_total_decimals: int = 2
    cashier_discount_limit_pct: Decimal = Decimal("5")
    # A till whose product list is older than this shows its time, then warns. Never stops a sale.
    catalog_note_hours: int = 1
    catalog_warn_hours: int = 24
    phone_sale_days: int = 30
    # How long a new quotation is good for.
    quotation_days: int = 7
    # Read only: the law's limit from which a sale needs the buyer's number.
    buyer_number_from: Decimal = HIGH_VALUE
    # The optional VAT forms the shop uses; 6.3 and 6.7 are always on for a registered shop.
    vat_forms: list[VatForm] = ["6.2.1", "6.10"]
    address_on_63: AddressOn63 = "registered_branch"
    till_receipt_63: bool = True
    sales_after_returns: bool = False
    # Input VAT is claimed back only when this is on. Off: it is part of what the goods cost.
    vat_registered: bool = False
    prices_include_vat: bool = False
    # Orders from the public page. No VAT rate of its own: the delivery fee takes the standard one.
    orders_enabled: bool = False
    delivery_enabled: bool = False
    delivery_fee: Decimal = Decimal("0")
    delivery_vat_rate_pct: Decimal | None = None
    # What the purchase pages add to the cost when they suggest a sale price.
    default_profit_type: Literal["none", "percent", "amount"] = "none"
    default_profit_value: Decimal = Decimal("0")
    # The terms the shop agreed to. Null: a shop from before 072 that has not agreed yet.
    terms_version: str | None = None
    terms_accepted_at: datetime | None = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}

# The date the shown privacy page and terms were last changed.
TermsVersion = Annotated[str, StringConstraints(pattern=r"^\d{4}-\d{2}-\d{2}$")]


class TermsAccept(BaseModel):
    terms_version: TermsVersion


class TenantSettingsUpdate(BaseModel):
    theme_id: str | None = Field(default=None, min_length=1, max_length=64)
    default_language: Literal["en", "bn"] | None = None
    # A web address, or an uploaded PNG/JPEG as a data URL. Only the upload is printed on PDFs.
    logo_url: str | None = Field(default=None, max_length=300_000)
    legal_title_en: str | None = None
    legal_title_bn: str | None = None
    bin: str | None = Field(default=None, max_length=64)
    default_vat_rate_pct: Decimal | None = Field(default=None, ge=0, le=100)
    module_access: dict[str, bool] | None = None
    address_en: str | None = Field(default=None, max_length=500)
    address_bn: str | None = Field(default=None, max_length=500)
    phone: str | None = Field(default=None, max_length=64)
    email: str | None = Field(default=None, max_length=254)
    website: str | None = Field(default=None, max_length=254)
    tin: str | None = Field(default=None, max_length=64)
    trade_license_no: str | None = Field(default=None, max_length=64)
    invoice_footer_en: str | None = Field(default=None, max_length=500)
    invoice_footer_bn: str | None = Field(default=None, max_length=500)
    invoice_terms: str | None = Field(default=None, max_length=300)
    bank_name: str | None = Field(default=None, max_length=120)
    bank_branch: str | None = Field(default=None, max_length=120)
    bank_account_name: str | None = Field(default=None, max_length=120)
    bank_account_no: str | None = Field(default=None, max_length=64)
    bank_routing_no: str | None = Field(default=None, max_length=32)
    pay_bkash_no: str | None = Field(default=None, max_length=32)
    pay_nagad_no: str | None = Field(default=None, max_length=32)
    pay_rocket_no: str | None = Field(default=None, max_length=32)
    # The text inside the shop's own Bangla QR; the router checks it.
    bangla_qr: str | None = Field(default=None, max_length=512)
    default_credit_limit: Decimal | None = Field(default=None, ge=0, max_digits=18, decimal_places=2)
    sale_line_decimals: int | None = Field(default=None, ge=0, le=2)
    cashier_discount_limit_pct: Decimal | None = Field(default=None, ge=0, le=100)
    # Only the admin may change them; the first must be less than the second.
    catalog_note_hours: int | None = Field(default=None, ge=1, le=719)
    catalog_warn_hours: int | None = Field(default=None, ge=2, le=720)
    # How long a sale the server has stays on the phone; 0 means for ever.
    phone_sale_days: Literal[0, 30, 90, 365] | None = None
    quotation_days: int | None = Field(default=None, ge=1, le=365)
    # Only the admin may change it.
    vat_forms: list[VatForm] | None = None
    address_on_63: AddressOn63 | None = None
    till_receipt_63: bool | None = None
    # Only the admin may change it.
    sales_after_returns: bool | None = None
    vat_registered: bool | None = None
    prices_include_vat: bool | None = None
    orders_enabled: bool | None = None
    delivery_enabled: bool | None = None
    delivery_fee: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)
    delivery_vat_rate_pct: Decimal | None = Field(default=None, ge=0, le=100, max_digits=5, decimal_places=2)
    default_profit_type: Literal["none", "percent", "amount"] | None = None
    default_profit_value: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)
    purchase_line_decimals: int | None = Field(default=None, ge=0, le=2)
    bill_total_decimals: int | None = Field(default=None, ge=0, le=2)
    # The shop's own payment gateway accounts. Only the admin; an empty value removes one.
    sslcommerz_store_id: str | None = Field(default=None, max_length=200)
    sslcommerz_store_password: str | None = Field(default=None, max_length=200)
    bkash_app_key: str | None = Field(default=None, max_length=200)
    bkash_app_secret: str | None = Field(default=None, max_length=200)
    bkash_username: str | None = Field(default=None, max_length=200)
    bkash_password: str | None = Field(default=None, max_length=200)
    nagad_merchant_id: str | None = Field(default=None, max_length=200)
    nagad_public_key: str | None = Field(default=None, max_length=4000)
    nagad_private_key: str | None = Field(default=None, max_length=4000)

    @field_validator("logo_url")
    @classmethod
    def check_logo(cls, value: str | None) -> str | None:
        if value is None or value.startswith(("https://", "http://")):
            return value
        if value.startswith(("data:image/png;base64,", "data:image/jpeg;base64,")):
            return value
        raise ValueError("Logo must be a web address or a PNG or JPEG image")

class TenantSettingsInternalOut(TenantSettingsOut):
    sslcommerz_store_id: str | None = None
    sslcommerz_store_password: str | None = None
    bkash_app_key: str | None = None
    bkash_app_secret: str | None = None
    bkash_username: str | None = None
    bkash_password: str | None = None
    nagad_merchant_id: str | None = None
    nagad_public_key: str | None = None
    nagad_private_key: str | None = None
