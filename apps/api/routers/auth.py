from __future__ import annotations

import jwt
from datetime import datetime, timedelta, timezone

import asyncpg
from fastapi import APIRouter, HTTPException
from passlib.context import CryptContext
from pydantic import BaseModel
from starlette.concurrency import run_in_threadpool

from core.superuser import ensure_superuser_staff, is_reserved_username, is_superuser_login
from core.tenant_context import TenantCtxDep

router = APIRouter(prefix="/v1/tenant/auth", tags=["auth"])
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# One shop day. Safe because every request checks the staff row (core.dependencies.has_role).
STAFF_TOKEN_LIFETIME = timedelta(hours=12)

class LoginBody(BaseModel):
    username: str
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"

def create_access_token(data: dict, expires_delta: timedelta | None = None):
    from core.config import get_settings
    settings = get_settings()
    to_encode = data.copy()
    now = datetime.now(timezone.utc)
    to_encode["exp"] = now + (expires_delta or timedelta(minutes=60))
    # With the fraction: a sign-in in the same second as a password reset must count as later.
    to_encode.setdefault("iat", now.timestamp())
    return jwt.encode(to_encode, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)

@router.post("/login", response_model=TokenResponse)
async def login(ctx: TenantCtxDep, body: LoginBody):
    from core.config import get_settings
    settings = get_settings()

    if ctx.dedicated_db is None and settings.testing:
        # Allow login in test mode with any valid looking strings
        token = create_access_token({
            "uid": "00000000-0000-0000-0000-000000000000",
            "tid": "00000000-0000-0000-0000-000000000000",
            "role": "admin"
        })
        return {"access_token": token, "token_type": "bearer"}

    if await run_in_threadpool(is_superuser_login, body.username, body.password, settings):
        async with ctx.transaction() as conn:
            uid = await ensure_superuser_staff(conn, ctx.tenant_id, settings)
        token = create_access_token({
            "uid": str(uid),
            "tid": str(ctx.tenant_id),
            "role": "admin",
            "su": True,
        }, STAFF_TOKEN_LIFETIME)
        return {"access_token": token, "token_type": "bearer"}

    # The super user's staff row in a shop can still hold the hash of an old password.
    if is_reserved_username(body.username, settings):
        raise HTTPException(status_code=401, detail="Invalid username or password")

    async with ctx.transaction() as conn:
        # FOR SHARE: a password reset waits for this sign-in, so a session opened with the
        # old password always gets an earlier time than the reset and is ended by it.
        row = await conn.fetchrow(
            "SELECT id, username, password_hash, role FROM tenant_data.staff "
            "WHERE username = $1 AND is_active = true FOR SHARE",
            body.username
        )
        issued_at = datetime.now(timezone.utc).timestamp()

        if not row or not await run_in_threadpool(pwd_context.verify, body.password, row["password_hash"]):
            raise HTTPException(status_code=401, detail="Invalid username or password")

    token = create_access_token({
        "uid": str(row["id"]),
        "tid": str(ctx.tenant_id),
        "role": row["role"],
        "iat": issued_at,
    }, STAFF_TOKEN_LIFETIME)
    
    return {"access_token": token, "token_type": "bearer"}
