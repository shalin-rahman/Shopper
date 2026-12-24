from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, field_validator, model_validator

from services.units import check_qty

def _barcode(value: str | None) -> str | None:
    """Printable ASCII, which is what a Code128 tag and the till's scanner carry."""
    value = (value or "").strip()
    if value and not all(" " <= ch <= "~" for ch in value):
        raise ValueError("A barcode can only have English letters, digits and symbols")
    return value or None

def _attributes(value: dict[str, str]) -> dict[str, str]:
    cleaned = {k.strip(): v.strip() for k, v in value.items() if k.strip() and v.strip()}
    if len(cleaned) > 20 or any(len(k) > 40 or len(v) > 200 for k, v in cleaned.items()):
        raise ValueError("At most 20 custom fields, with names up to 40 and values up to 200 characters")
    return cleaned

class ProductBase(BaseModel):
    sku: str = Field(..., min_length=1, max_length=128)
    name_en: str = Field(..., min_length=1)
    name_bn: str = Field(..., min_length=1)
    description_en: str | None = None
    description_bn: str | None = None
    unit: str = Field(default="pcs", max_length=32)
    buy_price: Decimal | None = Field(default=None, ge=0)
    sell_price: Decimal | None = Field(default=None, ge=0)
    mrp: Decimal | None = Field(default=None, ge=0)
    vat_rate_pct: Decimal = Field(default=Decimal("0"), ge=0)
    category_id: UUID | None = None
    stock_quantity: Decimal = Field(default=Decimal("0"), ge=0)
    marketplace_enabled: bool = False
    brand: str | None = Field(default=None, max_length=80)
    manufacturer: str | None = Field(default=None, max_length=80)
    size: str | None = Field(default=None, max_length=40)
    color: str | None = Field(default=None, max_length=40)
    model: str | None = Field(default=None, max_length=80)
    material: str | None = Field(default=None, max_length=80)
    supplier_id: UUID | None = None
    hs_code: str | None = Field(default=None, max_length=20)
    shelf_location: str | None = Field(default=None, max_length=40)
    warranty_months: int | None = Field(default=None, ge=0, le=600)
    reorder_level: Decimal | None = Field(default=None, ge=0)
    # The maker's barcode. Left out, one is made from the SKU.
    barcode: str | None = Field(default=None, max_length=64)
    # The shop's own fields, such as "Page count": "200".
    attributes: dict[str, str] = Field(default_factory=dict)

    @field_validator("barcode")
    @classmethod
    def check_barcode(cls, value: str | None) -> str | None:
        return _barcode(value)

    @field_validator("attributes")
    @classmethod
    def check_attributes(cls, value: dict[str, str]) -> dict[str, str]:
        return _attributes(value)

    @field_validator("sku", "name_en", "name_bn", "unit")
    @classmethod
    def strip_text_fields(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Field must not be blank")
        return value

class ProductCreate(ProductBase):
    @model_validator(mode="after")
    def check_stock(self):
        check_qty(self.unit, self.stock_quantity)
        return self

class ProductUpdate(BaseModel):
    name_en: str | None = None
    name_bn: str | None = None
    description_en: str | None = None
    description_bn: str | None = None
    unit: str | None = None
    buy_price: Decimal | None = Field(default=None, ge=0)
    sell_price: Decimal | None = Field(default=None, ge=0)
    mrp: Decimal | None = Field(default=None, ge=0)
    vat_rate_pct: Decimal | None = Field(default=None, ge=0)
    category_id: UUID | None = None
    is_active: bool | None = None
    stock_quantity: Decimal | None = Field(default=None, ge=0)
    marketplace_enabled: bool | None = None
    brand: str | None = Field(default=None, max_length=80)
    manufacturer: str | None = Field(default=None, max_length=80)
    size: str | None = Field(default=None, max_length=40)
    color: str | None = Field(default=None, max_length=40)
    model: str | None = Field(default=None, max_length=80)
    material: str | None = Field(default=None, max_length=80)
    supplier_id: UUID | None = None
    hs_code: str | None = Field(default=None, max_length=20)
    shelf_location: str | None = Field(default=None, max_length=40)
    warranty_months: int | None = Field(default=None, ge=0, le=600)
    reorder_level: Decimal | None = Field(default=None, ge=0)
    barcode: str | None = Field(default=None, max_length=64)
    attributes: dict[str, str] | None = None

    @field_validator("barcode")
    @classmethod
    def check_barcode(cls, value: str | None) -> str | None:
        return _barcode(value)

    @field_validator("attributes")
    @classmethod
    def check_attributes(cls, value: dict[str, str] | None) -> dict[str, str]:
        return _attributes(value or {})

    @field_validator("name_en", "name_bn", "unit")
    @classmethod
    def validate_required_text_updates(cls, value: str | None) -> str:
        if value is None:
            raise ValueError("Field cannot be null")
        value = value.strip()
        if not value:
            raise ValueError("Field must not be blank")
        return value

    @field_validator("stock_quantity")
    @classmethod
    def stock_quantity_must_not_be_null(cls, value: Decimal | None) -> Decimal:
        if value is None:
            raise ValueError("Stock quantity cannot be null")
        return value

class ProductOut(BaseModel):
    id: UUID
    tenant_id: UUID
    brand: str | None = None
    manufacturer: str | None = None
    size: str | None = None
    color: str | None = None
    variant_group: UUID | None = None
    model: str | None = None
    material: str | None = None
    supplier_id: UUID | None = None
    hs_code: str | None = None
    shelf_location: str | None = None
    warranty_months: int | None = None
    reorder_level: Decimal | None = None
    attributes: dict[str, str] = Field(default_factory=dict)
    category_id: UUID | None
    sku: str
    name_en: str
    name_bn: str
    description_en: str | None
    description_bn: str | None
    unit: str
    buy_price: Decimal | None
    sell_price: Decimal | None
    mrp: Decimal | None
    vat_rate_pct: Decimal
    barcode: str | None
    qr_payload: str | None
    stock_quantity: Decimal
    is_active: bool
    marketplace_enabled: bool = False
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}

class PackBase(BaseModel):
    name_en: str = Field(..., min_length=1, max_length=40)
    name_bn: str | None = Field(default=None, max_length=40)
    # How many base units it holds.
    factor: Decimal = Field(..., gt=1, max_digits=18, decimal_places=4)
    # Left out: the factor times the product's price.
    sell_price: Decimal | None = Field(default=None, gt=0, max_digits=18, decimal_places=4)
    barcode: str | None = Field(default=None, max_length=64)

    @field_validator("barcode")
    @classmethod
    def check_barcode(cls, value: str | None) -> str | None:
        return _barcode(value)

    @field_validator("name_en", "name_bn")
    @classmethod
    def strip_name(cls, value: str | None) -> str | None:
        return value and value.strip()

class PackCreate(PackBase):
    @field_validator("name_en")
    @classmethod
    def not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Field must not be blank")
        return value

class PackUpdate(PackBase):
    """Only what is sent changes. The names and the factor are fixed once a purchase or a sale names the pack."""
    name_en: str | None = Field(default=None, max_length=40)
    factor: Decimal | None = Field(default=None, gt=1, max_digits=18, decimal_places=4)
    is_active: bool | None = None

    @model_validator(mode="after")
    def no_empty_values(self):
        for name in ("name_en", "name_bn", "factor", "is_active"):
            if name in self.model_fields_set and not getattr(self, name) and getattr(self, name) is not False:
                raise ValueError(f"{name} cannot be empty")
        return self

class PackOut(BaseModel):
    id: UUID
    product_id: UUID
    name_en: str
    name_bn: str
    factor: Decimal
    sell_price: Decimal | None
    barcode: str | None
    is_active: bool

class LabelItem(BaseModel):
    product_id: UUID
    copies: int = Field(default=1, ge=1, le=500)

class LabelRequest(BaseModel):
    items: list[LabelItem] = Field(..., min_length=1, max_length=500)
    layout: Literal["roll", "a4"] = "roll"

class VariantRequest(BaseModel):
    """Sizes and colours to make from one product. Every combination becomes its own product."""

    sizes: list[str] = Field(default_factory=list, max_length=30)
    colors: list[str] = Field(default_factory=list, max_length=30)

    @field_validator("sizes", "colors")
    @classmethod
    def clean(cls, values: list[str]) -> list[str]:
        cleaned = list(dict.fromkeys(v.strip() for v in values if v.strip()))
        if any(len(v) > 40 for v in cleaned):
            raise ValueError("A size or colour can be at most 40 characters")
        return cleaned

class VariantResult(BaseModel):
    created: int
    skipped: int

class BrandOut(BaseModel):
    name: str
    manufacturer: str | None

class CategoryCreate(BaseModel):
    name_en: str = Field(..., min_length=1, max_length=80)
    name_bn: str | None = Field(default=None, max_length=80)

class CategoryOut(BaseModel):
    id: UUID
    name_en: str
    name_bn: str
