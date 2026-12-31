"""Plans and payments of the shops (U15): the platform admin records them, the shop's admin reads them."""

from __future__ import annotations

import json
from datetime import date, datetime, time
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field

from core.clock import SHOP_TZ
from core.dependencies import AdminDep
from core.tenant_context import TenantCtxDep
from routers.admin import PlatformAdminDep

router = APIRouter(tags=["billing"])

Money = Annotated[Decimal, Field(max_digits=10, decimal_places=2)]


class BillingBody(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    plan_name: str = Field(min_length=1, max_length=100)
    monthly_fee: Money = Field(ge=0)
    trial_ends_on: date | None = None  # left out: unchanged; null: the trial has no end


class PaymentBody(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    amount: Money = Field(gt=0)
    method: str = Field(min_length=1, max_length=40)
    reference: str = Field(default="", max_length=100)
    paid_on: date
    months: int = Field(ge=1, le=120)
    request_id: UUID
    reactivate: bool = False  # a suspended shop becomes active only when this is ticked


class CancelBody(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    reason: str = Field(min_length=1, max_length=500)


def _pool(request: Request):
    pool = getattr(request.app.state, "migrate_pool", None)
    if pool is None:
        raise HTTPException(status_code=503, detail="Migrate database pool not configured")
    return pool


async def _lock_shop(conn, tenant_id: UUID):
    # NO KEY UPDATE: see set_tenant_status.
    row = await conn.fetchrow(
        "SELECT id, subdomain, status, trial_ends_at FROM platform.tenants WHERE id = $1 FOR NO KEY UPDATE",
        tenant_id,
    )
    if row is None:
        raise HTTPException(status_code=404, detail="Tenant not found")
    return row


async def _audit(conn, tenant_id: UUID, table: str, record_id: UUID, action: str, old: dict | None, new: dict) -> None:
    await conn.execute(
        """
        INSERT INTO tenant_data.audit_log
            (tenant_id, table_name, record_id, action, old_values, new_values, changed_by)
        VALUES ($1, $2, $3, $4, $5::jsonb, $6::jsonb, 'platform-admin')
        """,
        tenant_id,
        table,
        record_id,
        action,
        None if old is None else json.dumps(old, default=str),
        json.dumps(new, default=str),
    )


async def _subscription(conn, tenant_id: UUID):
    return await conn.fetchrow(
        "SELECT id, plan_name, monthly_fee, expires_at FROM platform.subscriptions"
        " WHERE tenant_id = $1 AND status = 'active'",
        tenant_id,
    )


async def _set_status(conn, tenant_id: UUID, old: str, new: str) -> None:
    # A shop that becomes past_due gets its 14 days from today.
    await conn.execute(
        "UPDATE platform.tenants SET status = $2,"
        " last_payment_failed_at = CASE WHEN $2 = 'past_due' THEN now() END, updated_at = now()"
        " WHERE id = $1",
        tenant_id,
        new,
    )
    await _audit(conn, tenant_id, "platform.tenants", tenant_id, "UPDATE", {"status": old}, {"status": new})


async def _has_payment(conn, tenant_id: UUID) -> bool:
    return await conn.fetchval(
        "SELECT EXISTS (SELECT 1 FROM platform.billing_transactions"
        " WHERE tenant_id = $1 AND cancelled_at IS NULL)",
        tenant_id,
    )


async def _paid_until(conn, tenant_id: UUID) -> datetime | None:
    """The paid date as the payments that are not cancelled give it, taken in the order they were made."""
    payments = await conn.fetch(
        "SELECT transaction_date, extends_from, months, cancelled_at FROM platform.billing_transactions"
        " WHERE tenant_id = $1 AND extends_to IS NOT NULL ORDER BY transaction_date, id",
        tenant_id,
    )
    until = None
    # Time the first payment was added on top of, when the shop already had a date.
    if payments and payments[0]["extends_from"] > payments[0]["transaction_date"]:
        until = payments[0]["extends_from"]
    for p in payments:
        if p["cancelled_at"] is None:
            until = await conn.fetchval(
                "SELECT greatest($1::timestamptz, $2::timestamptz) + make_interval(months => $3)",
                until,
                p["transaction_date"],
                p["months"],
            )
    return until


def _day(at: datetime | None) -> date | None:
    return None if at is None else at.astimezone(SHOP_TZ).date()


async def _view(conn, tenant_id: UUID) -> dict:
    shop = await conn.fetchrow("SELECT status, trial_ends_at FROM platform.tenants WHERE id = $1", tenant_id)
    if shop is None:
        raise HTTPException(status_code=404, detail="Tenant not found")
    sub = await _subscription(conn, tenant_id)
    payments = await conn.fetch(
        """
        SELECT id, amount, method, reference, paid_on, months, cancelled_at, cancel_reason
        FROM platform.billing_transactions
        WHERE tenant_id = $1
        ORDER BY transaction_date DESC, id
        """,
        tenant_id,
    )
    return {
        "status": shop["status"],
        "trial_ends_on": _day(shop["trial_ends_at"]),
        "subscription": None
        if sub is None
        else {"plan_name": sub["plan_name"], "monthly_fee": sub["monthly_fee"], "paid_until": sub["expires_at"]},
        "payments": [dict(p) for p in payments],
    }


@router.get("/v1/admin/tenants/{tenant_id}/billing")
async def get_billing(request: Request, tenant_id: UUID, _admin: PlatformAdminDep):
    async with _pool(request).acquire() as conn:
        return await _view(conn, tenant_id)


@router.patch("/v1/admin/tenants/{tenant_id}/billing")
async def set_billing(request: Request, tenant_id: UUID, body: BillingBody, _admin: PlatformAdminDep):
    async with _pool(request).acquire() as conn, conn.transaction():
        shop = await _lock_shop(conn, tenant_id)
        old = await _subscription(conn, tenant_id)
        new = {"plan_name": body.plan_name, "monthly_fee": body.monthly_fee}
        if old is None:
            sub_id = await conn.fetchval(
                "INSERT INTO platform.subscriptions (tenant_id, plan_name, monthly_fee)"
                " VALUES ($1, $2, $3) RETURNING id",
                tenant_id,
                body.plan_name,
                body.monthly_fee,
            )
        else:
            sub_id = old["id"]
            await conn.execute(
                "UPDATE platform.subscriptions SET plan_name = $2, monthly_fee = $3, updated_at = now()"
                " WHERE id = $1",
                sub_id,
                body.plan_name,
                body.monthly_fee,
            )
        await _audit(
            conn,
            tenant_id,
            "platform.subscriptions",
            sub_id,
            "INSERT" if old is None else "UPDATE",
            None if old is None else {"plan_name": old["plan_name"], "monthly_fee": old["monthly_fee"]},
            new,
        )
        if "trial_ends_on" in body.model_fields_set and body.trial_ends_on != _day(shop["trial_ends_at"]):
            ends = (
                None
                if body.trial_ends_on is None
                else datetime.combine(body.trial_ends_on, time(23, 59, 59), tzinfo=SHOP_TZ)
            )
            await conn.execute(
                "UPDATE platform.tenants SET trial_ends_at = $2, updated_at = now() WHERE id = $1",
                tenant_id,
                ends,
            )
            await _audit(
                conn,
                tenant_id,
                "platform.tenants",
                tenant_id,
                "UPDATE",
                {"trial_ends_at": shop["trial_ends_at"]},
                {"trial_ends_at": ends},
            )
            # A shop that never paid, with time left again, is on trial: dunning must not suspend it.
            if (
                shop["status"] == "past_due"
                and (ends is None or ends > datetime.now(SHOP_TZ))
                and not await _has_payment(conn, tenant_id)
            ):
                await _set_status(conn, tenant_id, shop["status"], "trialing")
        return await _view(conn, tenant_id)


@router.post("/v1/admin/tenants/{tenant_id}/payments", status_code=201)
async def add_payment(
    request: Request, response: Response, tenant_id: UUID, body: PaymentBody, _admin: PlatformAdminDep
):
    async with _pool(request).acquire() as conn, conn.transaction():
        shop = await _lock_shop(conn, tenant_id)
        sent = await conn.fetchrow(
            "SELECT tenant_id, amount, months FROM platform.billing_transactions WHERE request_id = $1",
            body.request_id,
        )
        if sent is not None:
            if sent["tenant_id"] != tenant_id:
                raise HTTPException(status_code=409, detail="This request_id is another shop's payment")
            if (sent["amount"], sent["months"]) != (body.amount, body.months):
                raise HTTPException(
                    status_code=409, detail="This request_id was used with another amount or months"
                )
            response.status_code = 200
            return await _view(conn, tenant_id)

        sub = await _subscription(conn, tenant_id)
        sub_id = (
            sub["id"]
            if sub
            else await conn.fetchval(
                "INSERT INTO platform.subscriptions (tenant_id, plan_name, monthly_fee)"
                " VALUES ($1, 'Standard', 0) RETURNING id",
                tenant_id,
            )
        )
        period = await conn.fetchrow(
            """
            SELECT greatest(coalesce(expires_at, now()), now()) AS start,
                   greatest(coalesce(expires_at, now()), now()) + make_interval(months => $2) AS stop
            FROM platform.subscriptions WHERE id = $1
            """,
            sub_id,
            body.months,
        )
        await conn.execute(
            "UPDATE platform.subscriptions SET expires_at = $2, updated_at = now() WHERE id = $1",
            sub_id,
            period["stop"],
        )
        activates = shop["status"] in ("trialing", "past_due") or (
            shop["status"] == "suspended" and body.reactivate
        )
        payment_id = await conn.fetchval(
            """
            INSERT INTO platform.billing_transactions
                (tenant_id, shop_code, amount, method, reference, paid_on, months, request_id,
                 extends_from, extends_to, previous_status)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
            RETURNING id
            """,
            tenant_id,
            shop["subdomain"],
            body.amount,
            body.method,
            body.reference,
            body.paid_on,
            body.months,
            body.request_id,
            period["start"],
            period["stop"],
            shop["status"] if activates else None,
        )
        await _audit(
            conn,
            tenant_id,
            "platform.billing_transactions",
            payment_id,
            "INSERT",
            None,
            {**body.model_dump(exclude={"request_id", "reactivate"}), "paid_until": period["stop"]},
        )
        if activates:
            await _set_status(conn, tenant_id, shop["status"], "active")
        return await _view(conn, tenant_id)


@router.post("/v1/admin/tenants/{tenant_id}/payments/{payment_id}/cancel")
async def cancel_payment(
    request: Request, tenant_id: UUID, payment_id: UUID, body: CancelBody, _admin: PlatformAdminDep
):
    async with _pool(request).acquire() as conn, conn.transaction():
        shop = await _lock_shop(conn, tenant_id)
        payment = await conn.fetchrow(
            "SELECT cancelled_at, extends_from, extends_to, months FROM platform.billing_transactions"
            " WHERE id = $1 AND tenant_id = $2",
            payment_id,
            tenant_id,
        )
        if payment is None:
            raise HTTPException(status_code=404, detail="Payment not found")
        if payment["cancelled_at"] is not None:
            raise HTTPException(status_code=409, detail="This payment is already cancelled")
        await conn.execute(
            "UPDATE platform.billing_transactions SET cancelled_at = now(), cancel_reason = $2 WHERE id = $1",
            payment_id,
            body.reason,
        )
        live = await _has_payment(conn, tenant_id)
        if payment["extends_to"] is not None:
            # Payments recorded before migration 069 carry no dates: while only those
            # stand, take the cancelled months back off instead of clearing the date.
            await conn.execute(
                "UPDATE platform.subscriptions SET updated_at = now(), expires_at = CASE"
                " WHEN $2::timestamptz IS NULL AND $3::boolean THEN expires_at - make_interval(months => $4)"
                " ELSE $2::timestamptz END"
                " WHERE tenant_id = $1 AND status = 'active'",
                tenant_id,
                await _paid_until(conn, tenant_id),
                live,
                payment["months"],
            )
        # With no payment left, the shop goes back to what it was, unless its status was changed since.
        if not live and shop["status"] == "active":
            previous = await conn.fetchval(
                "SELECT previous_status FROM platform.billing_transactions"
                " WHERE tenant_id = $1 AND previous_status IS NOT NULL ORDER BY transaction_date DESC LIMIT 1",
                tenant_id,
            )
            if previous:
                await _set_status(conn, tenant_id, "active", previous)
        if not live:
            # What the payments replaced has been given back, or no longer applies.
            await conn.execute(
                "UPDATE platform.billing_transactions SET previous_status = NULL WHERE tenant_id = $1",
                tenant_id,
            )
        await _audit(
            conn,
            tenant_id,
            "platform.billing_transactions",
            payment_id,
            "UPDATE",
            {"cancelled": False},
            {"cancelled": True, "reason": body.reason},
        )
        return await _view(conn, tenant_id)


@router.get("/v1/tenant/billing")
async def shop_billing(request: Request, ctx: TenantCtxDep, _auth: AdminDep):
    async with _pool(request).acquire() as conn:
        shop = await conn.fetchrow(
            "SELECT status, trial_ends_at FROM platform.tenants WHERE id = $1", ctx.tenant_id
        )
        sub = await _subscription(conn, ctx.tenant_id)
    paid_until = sub["expires_at"] if sub else None
    status = shop["status"] if shop else None
    ends_on = _day(shop["trial_ends_at"] if status == "trialing" else paid_until)
    return {
        "status": status,
        "plan_name": sub["plan_name"] if sub else None,
        "monthly_fee": sub["monthly_fee"] if sub else None,
        "paid_until": _day(paid_until),
        "trial_ends_on": _day(shop["trial_ends_at"]) if shop else None,
        "ends_on": ends_on,
        "days_left": None if ends_on is None else (ends_on - datetime.now(SHOP_TZ).date()).days,
    }
