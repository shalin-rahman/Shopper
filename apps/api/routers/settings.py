from __future__ import annotations
import json
from datetime import datetime
from decimal import Decimal
from uuid import UUID
import asyncpg
from fastapi import APIRouter, HTTPException
from schemas import TenantSettingsOut, TenantSettingsUpdate, TermsAccept
from core.tenant_context import TenantCtxDep
from core.dependencies import AdminDep, ManagerDep, SettingsDep, StaffDep
from services import secrets_box
from services.secrets_box import SECRET_COLUMNS

router = APIRouter(prefix="/v1/tenant/settings", tags=["settings"])

PROFILE_FIELDS = (
    "address_en",
    "address_bn",
    "phone",
    "email",
    "website",
    "tin",
    "trade_license_no",
    "invoice_footer_en",
    "invoice_footer_bn",
    "invoice_terms",
    "bank_name",
    "bank_branch",
    "bank_account_name",
    "bank_account_no",
    "bank_routing_no",
    "pay_bkash_no",
    "pay_nagad_no",
    "pay_rocket_no",
)
# Saved as typed, and sent back to the admin only.
GATEWAY_IDS = ("sslcommerz_store_id", "bkash_app_key", "bkash_username", "nagad_merchant_id", "nagad_public_key")
GATEWAY_FIELDS = (*GATEWAY_IDS, *SECRET_COLUMNS)
_COLUMNS = (
    "tenant_id, theme_id, default_language, logo_url, legal_title_en, legal_title_bn, "
    "bin, default_vat_rate_pct, module_access, default_credit_limit, "
    "sale_line_decimals, purchase_line_decimals, bill_total_decimals, "
    "cashier_discount_limit_pct, catalog_note_hours, catalog_warn_hours, phone_sale_days, "
    "vat_forms, address_on_63, till_receipt_63, sales_after_returns, "
    "vat_registered, prices_include_vat, default_profit_type, default_profit_value, "
    "orders_enabled, delivery_enabled, delivery_fee, delivery_vat_rate_pct, "
    "terms_version, terms_accepted_at, created_at, updated_at, "
    + ", ".join(PROFILE_FIELDS)
    + "".join(f", {column}" for column in GATEWAY_IDS)
    + "".join(f", COALESCE({column}, '') <> '' AS {column}_set" for column in SECRET_COLUMNS)
)
# These columns are NOT NULL in platform.tenant_settings.
_REQUIRED = ("theme_id", "default_language", "default_vat_rate_pct", "module_access",
             "sale_line_decimals", "purchase_line_decimals", "bill_total_decimals",
             "cashier_discount_limit_pct", "catalog_note_hours", "catalog_warn_hours",
             "phone_sale_days", "vat_forms", "address_on_63", "till_receipt_63",
             "sales_after_returns", "vat_registered", "prices_include_vat", "default_profit_type", "default_profit_value",
             "orders_enabled", "delivery_enabled", "delivery_fee")

def _row_to_out(row: asyncpg.Record, auth: dict) -> TenantSettingsOut:
    d = dict(row)
    if auth.get("role") != "admin":
        d.update(dict.fromkeys(GATEWAY_IDS))
    if d.get("default_vat_rate_pct") is not None:
        d["default_vat_rate_pct"] = Decimal(str(d["default_vat_rate_pct"]))
    # The pool has no JSONB codec, so asyncpg returns the column as text.
    if isinstance(d.get("module_access"), str):
        d["module_access"] = json.loads(d["module_access"])
    return TenantSettingsOut(**d)

def _prepare_gateway_fields(fields: dict, key: str | None) -> None:
    for name in fields.keys() & set(GATEWAY_FIELDS):
        fields[name] = (fields[name] or "").strip() or None
        if name in SECRET_COLUMNS and fields[name]:
            try:
                fields[name] = secrets_box.seal(fields[name], key)
            except secrets_box.SecretUnreadable:
                raise HTTPException(
                    status_code=503,
                    detail="This server cannot store gateway secrets yet: SECRETS_KEY is not set or is not a key",
                ) from None

@router.get("", response_model=TenantSettingsOut)
async def get_tenant_settings(ctx: TenantCtxDep, _auth: StaffDep, settings: SettingsDep):
    if not ctx.subdomain:
        raise HTTPException(status_code=400, detail="Tenant subdomain required")
    if ctx.dedicated_db is None and settings.testing:  # mocked
        return TenantSettingsOut(tenant_id=UUID("00000000-0000-0000-0000-000000000000"), theme_id="default", logo_url=None, legal_title_en="Shopper Demo", legal_title_bn="শপার ডেমো", bin="123456789-0101", default_language="en", default_vat_rate_pct=Decimal("15.0"), module_access={"pos": True, "inventory": True}, created_at=datetime.now(), updated_at=datetime.now())
    async with ctx.transaction() as conn:
        row = await conn.fetchrow(
            f"SELECT {_COLUMNS} FROM platform.tenant_settings WHERE tenant_id = $1",
            ctx.tenant_id,
        )
    if not row:
        raise HTTPException(status_code=404, detail="Tenant settings not provisioned")
    return _row_to_out(row, _auth)

@router.patch("", response_model=TenantSettingsOut)
async def update_tenant_settings(ctx: TenantCtxDep, body: TenantSettingsUpdate, _auth: ManagerDep, settings: SettingsDep):
    fields = body.model_dump(exclude_unset=True)
    if not fields:
        return await get_tenant_settings(ctx, _auth, settings)
    cleared = [key for key in _REQUIRED if key in fields and fields[key] is None]
    if cleared:
        raise HTTPException(status_code=422, detail=f"These settings cannot be empty: {', '.join(cleared)}")
    if "sales_after_returns" in fields and _auth.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Only the admin chooses how sales are shown")
    if "vat_registered" in fields and _auth.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Only the admin says whether the shop is registered for VAT")
    if "prices_include_vat" in fields and _auth.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Only the admin says whether prices include VAT")
    if "vat_forms" in fields and _auth.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Only the admin chooses the VAT forms")
    if fields.keys() & {"catalog_note_hours", "catalog_warn_hours"} and _auth.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Only the admin sets when a till's product list counts as old")
    if fields.keys() & set(GATEWAY_FIELDS):
        if _auth.get("role") != "admin":
            raise HTTPException(status_code=403, detail="Only the admin sets the payment gateway accounts")
        _prepare_gateway_fields(fields, settings.secrets_key)
    if "module_access" in fields:
        fields["module_access"] = json.dumps(fields["module_access"])

    # updated_at is set by the table's touch trigger.
    set_parts = [
        f"{key} = ${index + 1}::jsonb" if key == "module_access" else f"{key} = ${index + 1}"
        for index, key in enumerate(fields)
    ]
    args = [*fields.values(), ctx.tenant_id]
    try:
        async with ctx.transaction() as conn:
            row = await conn.fetchrow(
                f"UPDATE platform.tenant_settings SET {', '.join(set_parts)} "
                f"WHERE tenant_id = ${len(args)} RETURNING {_COLUMNS}",
                *args,
            )
    except asyncpg.CheckViolationError as exc:
        # The table compares the two hours, so a request with only one of them is checked too.
        if exc.constraint_name != "tenant_settings_catalog_hours":
            raise
        raise HTTPException(
            status_code=422, detail="The time for the note must be shorter than the time for the warning"
        ) from None
    if not row:
        raise HTTPException(status_code=404, detail="Tenant settings not provisioned")
    return _row_to_out(row, _auth)


@router.post("/terms", response_model=TenantSettingsOut)
async def accept_terms(ctx: TenantCtxDep, body: TermsAccept, _auth: AdminDep):
    """The admin agrees for the shop. Only then does the platform owner see its monthly sales total."""
    async with ctx.transaction() as conn:
        row = await conn.fetchrow(
            "UPDATE platform.tenant_settings SET terms_version = $1, terms_accepted_at = now() "
            f"WHERE tenant_id = $2 RETURNING {_COLUMNS}",
            body.terms_version, ctx.tenant_id,
        )
    if not row:
        raise HTTPException(status_code=404, detail="Tenant settings not provisioned")
    return _row_to_out(row, _auth)
