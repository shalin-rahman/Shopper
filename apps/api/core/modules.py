"""`module_access` enforcement (X3). A module that is off refuses changes; a missing key means on (D3).

Reads stay open, because pages of other modules use them (a sale looks up its customer,
a product its supplier). The till is the exception: see `require_pos_module`.
"""

from __future__ import annotations

from fastapi import Depends, HTTPException, Request

from core.dependencies import StaffDep
from core.tenant_context import TenantCtxDep

_READS = ("GET", "HEAD", "OPTIONS")


async def _check(request: Request, ctx: TenantCtxDep, key: str) -> None:
    # Unit tests run without a database.
    if getattr(request.app.state, "db_pool", None) is None:
        return
    async with ctx.transaction() as conn:
        off = await conn.fetchval(
            "SELECT module_access->>$1 = 'false' FROM platform.tenant_settings "
            "WHERE tenant_id = tenant_data.app_tenant_id()",
            key,
        )
    if off is True:
        raise HTTPException(status_code=403, detail=f"The {key} module is turned off for this shop")


def require_module(key: str):
    async def dependency(request: Request, ctx: TenantCtxDep, _auth: StaffDep) -> None:
        if request.method not in _READS:
            await _check(request, ctx, key)

    return Depends(dependency)


async def _pos(request: Request, ctx: TenantCtxDep, _auth: StaffDep) -> None:
    await _check(request, ctx, "pos")


# On the till's download only. Uploaded sales already happened, so they are always accepted.
require_pos_module = Depends(_pos)
