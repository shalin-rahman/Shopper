from __future__ import annotations

import secrets

import jwt
from datetime import datetime, timedelta, timezone
from uuid import UUID

from fastapi import APIRouter, HTTPException
from passlib.context import CryptContext
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from core.config import get_settings
from core.dependencies import TOKEN_AUDIENCE, TOKEN_ISSUER, StaffDep
from core.superuser import ensure_superuser_staff, is_reserved_username, is_superuser_login
from core.tenant_context import TenantCtxDep
from services import login_limit
from services.password_rules import refuse_weak_password

router = APIRouter(prefix="/v1/tenant/auth", tags=["auth"])
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
# The hash of a random password nobody has, at the cost new passwords get. An unknown name is
# checked against it, so its answer takes as long as a wrong password.
_NO_SUCH_USER_HASH = pwd_context.hash(secrets.token_urlsafe(32))

def _session_lifetime() -> timedelta:
    # One shop day by default. Safe because every request checks the staff row (core.dependencies.has_role).
    return timedelta(hours=get_settings().staff_session_hours)

class LoginBody(BaseModel):
    username: str = Field(max_length=128)
    password: str = Field(max_length=128)

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"

def create_access_token(data: dict, expires_delta: timedelta | None = None):
    settings = get_settings()
    to_encode = data.copy()
    if "uid" in data:
        to_encode.setdefault("sub", str(data["uid"]))
    now = datetime.now(timezone.utc)
    to_encode["exp"] = now + (expires_delta or timedelta(minutes=60))
    # With the fraction: a sign-in in the same second as a password reset must count as later.
    to_encode.setdefault("iat", now.timestamp())
    to_encode.update(iss=TOKEN_ISSUER, aud=TOKEN_AUDIENCE)
    return jwt.encode(to_encode, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)

@router.post("/login", response_model=TokenResponse)
async def login(ctx: TenantCtxDep, body: LoginBody):
    settings = get_settings()

    if ctx.dedicated_db is None and settings.testing:
        # Allow login in test mode with any valid looking strings
        token = create_access_token({
            "uid": "00000000-0000-0000-0000-000000000000",
            "tid": "00000000-0000-0000-0000-000000000000",
            "role": "admin"
        })
        return {"access_token": token, "token_type": "bearer"}

    # The platform admin's account is one account, whichever shop it is tried in.
    reserved = is_reserved_username(body.username, settings)
    attempt = await login_limit.start(ctx.request, None if reserved else ctx.tenant_id, body.username)

    # Only for that name: any sign-in then costs one password check, so timing does not tell which name it is.
    if reserved and await run_in_threadpool(is_superuser_login, body.username, body.password, settings):
        await attempt.succeeded()
        async with ctx.transaction() as conn:
            uid = await ensure_superuser_staff(conn, ctx.tenant_id, settings)
        token = create_access_token({
            "uid": str(uid),
            "tid": str(ctx.tenant_id),
            "role": "admin",
            "su": True,
        }, _session_lifetime())
        return {"access_token": token, "token_type": "bearer"}

    # The super user's staff row in a shop can still hold the hash of an old password.
    if reserved:
        raise HTTPException(status_code=401, detail="Invalid username or password")

    async with ctx.transaction() as conn:
        # FOR SHARE: a password reset waits for this sign-in, so a session opened with the
        # old password always gets an earlier time than the reset and is ended by it.
        row = await conn.fetchrow(
            "SELECT id, username, password_hash, role FROM tenant_data.staff "
            # The owner signs in through the settings only, so a former owner's row opens nothing.
            "WHERE username = $1 AND is_active = true AND NOT is_platform_owner FOR SHARE",
            body.username
        )
        issued_at = datetime.now(timezone.utc).timestamp()

        password_hash = row["password_hash"] if row else _NO_SUCH_USER_HASH
        password_ok = await run_in_threadpool(pwd_context.verify, body.password, password_hash)
        if not row or not password_ok:
            raise HTTPException(status_code=401, detail="Invalid username or password")

    await attempt.succeeded()
    token = create_access_token({
        "uid": str(row["id"]),
        "tid": str(ctx.tenant_id),
        "role": row["role"],
        "iat": issued_at,
    }, _session_lifetime())
    
    return {"access_token": token, "token_type": "bearer"}


class PasswordChange(BaseModel):
    current_password: str = Field(max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


@router.post("/password", response_model=TokenResponse)
async def change_password(ctx: TenantCtxDep, body: PasswordChange, auth: StaffDep):
    """Change your own password. Every older session ends; the answer is the new one."""
    async with ctx.transaction() as conn:
        username = await conn.fetchval(
            "SELECT username FROM tenant_data.staff WHERE id = $1", UUID(str(auth["uid"]))
        )
    # The super user's password is a server setting, not a staff row. Refused before the
    # login limit, so that no try is counted against it.
    if username and is_reserved_username(username, get_settings()):
        raise HTTPException(status_code=409, detail="This password is set on the server")
    # A signed-in session must not be a way to guess the password: the login limit applies.
    attempt = await login_limit.start(ctx.request, ctx.tenant_id, username or str(auth["uid"]))
    async with ctx.transaction() as conn:
        row = await conn.fetchrow(
            "SELECT username, password_hash FROM tenant_data.staff WHERE id = $1 FOR NO KEY UPDATE",
            UUID(str(auth["uid"])),
        )
        # 403, not 401: the session is fine, and the screens sign out on a 401.
        if not row or not await run_in_threadpool(pwd_context.verify, body.current_password, row["password_hash"]):
            raise HTTPException(status_code=403, detail="The current password is wrong")
        await attempt.succeeded()
        refuse_weak_password(body.new_password, row["username"], ctx.subdomain)
        changed = datetime.now(timezone.utc)
        await conn.execute(
            "UPDATE tenant_data.staff SET password_hash = $2, sessions_valid_from = $3, updated_at = now()"
            " WHERE id = $1",
            UUID(str(auth["uid"])), await run_in_threadpool(pwd_context.hash, body.new_password), changed,
        )
    token = create_access_token({
        "uid": str(auth["uid"]),
        "tid": str(ctx.tenant_id),
        "role": auth["role"],
        "iat": changed.timestamp(),
    }, _session_lifetime())
    return {"access_token": token, "token_type": "bearer"}
