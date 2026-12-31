"""FastAPI dependency aliases — prefer Depends() over calling get_settings() inside route bodies."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import Depends

from core.config import Settings, get_settings


def configure_settings() -> Settings:
    return get_settings()


SettingsDep = Annotated[Settings, Depends(configure_settings)]


import jwt
from typing import Any
from uuid import UUID
from fastapi import Header, HTTPException, Request

from services.stock import main_branch_id
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

auth_scheme = HTTPBearer(auto_error=False)

TOKEN_ISSUER = "shopper"
TOKEN_AUDIENCE = "shopper-api"
_STARTED = datetime.now(timezone.utc)


def decode_token(token: str, settings: Settings) -> dict[str, Any]:
    """A signed, unexpired token made by this API for this API, or jwt.InvalidTokenError."""
    payload = jwt.decode(
        token,
        settings.jwt_secret_key,
        algorithms=[settings.jwt_algorithm],
        options={"require": ["exp", "sub"], "verify_aud": False},
    )
    # 2026-12-30: tokens issued before this release have neither claim. They pass for one staff
    # session length after the API starts, so no one is signed out. Remove after the release.
    if "iss" not in payload and "aud" not in payload:
        if datetime.now(timezone.utc) < _STARTED + timedelta(hours=settings.staff_session_hours):
            return payload
    if payload.get("iss") != TOKEN_ISSUER or payload.get("aud") != TOKEN_AUDIENCE:
        raise jwt.InvalidTokenError("Token was not made for this API")
    return payload


async def _current_staff(request: Request, ctx, payload: dict[str, Any]) -> dict[str, Any]:
    """The token's staff row, read once per request. 401 when the account or session has ended."""
    cached = getattr(request.state, "staff", None)
    if cached is not None:
        return cached
    try:
        uid = UUID(str(payload.get("uid")))
    except ValueError:
        raise HTTPException(status_code=401, detail="Invalid token")
    async with ctx.transaction() as conn:
        row = await conn.fetchrow(
            "SELECT id, role, is_active, sessions_valid_from FROM tenant_data.staff WHERE id = $1",
            uid,
        )
    if row is None or not row["is_active"]:
        raise HTTPException(status_code=401, detail="This account is not active")
    valid_from = row["sessions_valid_from"]
    if valid_from is not None and float(payload.get("iat") or 0) < valid_from.timestamp():
        raise HTTPException(status_code=401, detail="Session ended. Sign in again")
    request.state.staff = dict(row)
    # tenant_transaction writes this name in the change log.
    request.state.staff_id = str(row["id"])
    return request.state.staff


def has_role(allowed_roles: list[str]):
    async def dependency(
        request: Request,
        credentials: HTTPAuthorizationCredentials | None = Depends(auth_scheme),
    ) -> dict[str, Any]:
        from core.config import get_settings
        from core.tenant_context import resolve_tenant_ctx, subdomain_from_request

        settings = get_settings()
        
        if not credentials:
            if settings.testing and (
                subdomain_from_request(request) == "demo"
                or "localhost" in request.headers.get("host", "")
            ):
                ctx = await resolve_tenant_ctx(request, settings)
                return {
                    "sub": "dev-guest",
                    "uid": "00000000-0000-0000-0000-000000000000",
                    "tid": str(ctx.tenant_id),
                    "role": "admin",
                    "tenant_id": str(ctx.tenant_id),
                }
            raise HTTPException(status_code=401, detail="Not authenticated")

        try:
            payload = decode_token(credentials.credentials, settings)
            # A token without a tenant is refused here too.
            ctx = await resolve_tenant_ctx(request, settings)
            if str(payload.get("tid") or "") != str(ctx.tenant_id):
                raise HTTPException(
                    status_code=403,
                    detail="Token tenant does not match the requested tenant",
                )
            # The role comes from the database, so a change applies to the next request.
            # Unit tests run without a database and use the token's role.
            if not (settings.testing and getattr(request.app.state, "db_pool", None) is None):
                staff = await _current_staff(request, ctx, payload)
                payload["role"] = staff["role"]
            if payload.get("role") not in allowed_roles:
                raise HTTPException(status_code=403, detail="Insufficient permissions")
            return payload
        except jwt.PyJWTError:
            raise HTTPException(status_code=401, detail="Invalid token")
    return dependency

MANAGER_ROLES = ["admin", "manager"]

StaffDep = Annotated[dict[str, Any], Depends(has_role(["admin", "manager", "accountant", "cashier"]))]
AccountantDep = Annotated[dict[str, Any], Depends(has_role(["admin", "manager", "accountant"]))]
ManagerDep = Annotated[dict[str, Any], Depends(has_role(MANAGER_ROLES))]
AdminDep = Annotated[dict[str, Any], Depends(has_role(["admin"]))]


class BranchChoice:
    """The branch a request works on. resolve() checks it inside the caller's RLS transaction."""

    def __init__(self, branch_id: UUID | None, staff_uid: UUID | None = None):
        self.branch_id = branch_id
        # Set for roles that may only work at their own branch.
        self.staff_uid = staff_uid

    async def _home_branch(self, conn) -> UUID:
        staff = await conn.fetchrow(
            "SELECT branch_id FROM tenant_data.staff WHERE id = $1", self.staff_uid
        )
        if staff is None:
            raise HTTPException(status_code=403, detail="Unknown staff member")
        # A staff member with no branch set works at the main branch.
        return staff["branch_id"] or await main_branch_id(conn)

    async def limited_to(self, conn) -> UUID | None:
        """The only branch this caller may see, or None when any."""
        return None if self.staff_uid is None else await self._home_branch(conn)

    async def check_access(self, conn, branch_id: UUID) -> None:
        """Refuse a branch-limited caller acting on a record that belongs to another branch."""
        if self.staff_uid is not None and branch_id != await self._home_branch(conn):
            raise HTTPException(status_code=403, detail="You can only work at your own branch")

    async def resolve_for(self, conn, branch_id: UUID) -> UUID:
        """Resolve a record's own branch, ignoring the request header, with the same checks as resolve()."""
        return await BranchChoice(branch_id, self.staff_uid).resolve(conn)

    async def resolve(self, conn) -> UUID:
        branch_id = self.branch_id
        if self.staff_uid is not None:
            home = await self._home_branch(conn)
            if branch_id is not None and branch_id != home:
                raise HTTPException(status_code=403, detail="You can only work at your own branch")
            branch_id = home
        if branch_id is None:
            return await main_branch_id(conn)
        # RLS hides other tenants' branches, so they fail the same way as unknown ones.
        # FOR SHARE makes a deactivation wait until this transaction ends. Without it,
        # stock could be written to a branch that was deactivated mid-request.
        found = await conn.fetchval(
            "SELECT id FROM tenant_data.branches WHERE id = $1 AND is_active FOR SHARE",
            branch_id,
        )
        if found is None:
            raise HTTPException(status_code=400, detail="Unknown or inactive branch")
        return found


LIMITED_BRANCH_ROLES = ("cashier", "accountant")


def limited_staff_uid(auth: dict[str, Any]) -> UUID | None:
    """The staff id when this role is held to its own branch, else None."""
    if auth.get("role") in LIMITED_BRANCH_ROLES:
        return UUID(str(auth["uid"]))
    return None


def current_branch(auth: StaffDep, x_shopper_branch: str | None = Header(default=None)) -> BranchChoice:
    staff_uid = limited_staff_uid(auth)
    if not x_shopper_branch:
        return BranchChoice(None, staff_uid)
    try:
        return BranchChoice(UUID(x_shopper_branch), staff_uid)
    except ValueError:
        raise HTTPException(status_code=400, detail="X-Shopper-Branch must be a UUID")


BranchDep = Annotated[BranchChoice, Depends(current_branch)]
