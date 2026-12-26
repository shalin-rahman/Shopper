"""Excel import of products, customers and suppliers (D11). The rules are in services/excel_import.py."""

from __future__ import annotations

from uuid import UUID

import asyncpg
from fastapi import APIRouter, File, HTTPException, Response, UploadFile

from core.dependencies import ManagerDep, SettingsDep
from core.tenant_context import TenantCtxDep
from schemas.imports import ImportReport
from services.excel_import import MAX_BYTES, read_workbook, run_import, template

router = APIRouter(prefix="/v1/tenant/import", tags=["import"])

_XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


@router.get("/template", response_class=Response)
async def download_template(_auth: ManagerDep):
    return Response(
        content=template(), media_type=_XLSX,
        headers={"Content-Disposition": 'attachment; filename="shopper-import.xlsx"'},
    )


@router.post("", response_model=ImportReport)
async def import_file(
    ctx: TenantCtxDep, settings: SettingsDep, auth: ManagerDep, file: UploadFile = File(...), dry_run: bool = True,
):
    """`dry_run` only checks. Else all rows are saved or, when one is wrong, none: 422 with the report."""
    if not (file.filename or "").lower().endswith(".xlsx"):
        raise HTTPException(status_code=422, detail="Choose an Excel file that ends in .xlsx")
    # The proxy allows more, so the limit is here.
    data = await file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(status_code=413, detail="The file is larger than 1 MB")
    sheets = read_workbook(data)
    try:
        async with ctx.transaction() as conn:
            report = await run_import(conn, ctx, settings, UUID(str(auth["uid"])), sheets, dry_run)
    except asyncpg.exceptions.UniqueViolationError:
        raise HTTPException(status_code=409, detail="The shop changed meanwhile. Check the file again")
    if report["errors"] and not dry_run:
        raise HTTPException(status_code=422, detail=report)
    return report
