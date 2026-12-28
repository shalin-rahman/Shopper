"""Error reports: the web app and the till send them, the platform admin reads them (D23)."""

from __future__ import annotations

from typing import Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from core.dependencies import StaffDep
from routers.admin import PlatformAdminDep
from services import error_reports

router = APIRouter(tags=["errors"])


class ErrorReportIn(BaseModel):
    source: Literal["web", "mobile"]
    app_version: str = Field(max_length=40)
    place: str = Field(max_length=500)
    error_type: str = Field(max_length=200)
    message: str = Field(default="", max_length=4000)
    stack: str = Field(default="", max_length=100_000)


@router.post("/v1/tenant/errors", status_code=204)
async def report_error(request: Request, body: ErrorReportIn, auth: StaffDep):
    await error_reports.record(
        request,
        source=body.source,
        app_version=error_reports.clean_name(body.app_version, 40),
        place=error_reports.clean_place(body.place),
        error_type=error_reports.clean_name(body.error_type),
        message=error_reports.clean_message(body.message),
        stack=error_reports.clean_stack(body.stack),
    )


def _pool(request: Request):
    pool = getattr(request.app.state, "db_pool", None)
    if pool is None:
        raise HTTPException(status_code=503, detail="Principal database unavailable")
    return pool


@router.get("/v1/admin/errors")
async def list_errors(request: Request, _: PlatformAdminDep):
    async with _pool(request).acquire() as conn:
        rows = await conn.fetch(
            """
            SELECT e.id, e.source, e.app_version, e.place, e.error_type, e.message, e.stack,
                   t.subdomain AS shop, e.trace_id, e.first_seen, e.last_seen, e.count, e.done_at
            FROM platform.error_reports e
            LEFT JOIN platform.tenants t ON t.id = e.tenant_id
            ORDER BY e.last_seen DESC
            LIMIT 200
            """
        )
        open_count = await conn.fetchval("SELECT count(*) FROM platform.error_reports WHERE done_at IS NULL")
    return {"items": [dict(r) for r in rows], "open": open_count}


@router.post("/v1/admin/errors/{id}/done", status_code=204)
async def finish_error(request: Request, id: UUID, _: PlatformAdminDep):
    async with _pool(request).acquire() as conn:
        done = await conn.execute("UPDATE platform.error_reports SET done_at = now() WHERE id = $1", id)
    if done == "UPDATE 0":
        raise HTTPException(status_code=404, detail="Error report not found")
