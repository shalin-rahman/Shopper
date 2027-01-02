"""IMEI and serial numbers: find one with its history, and put right what is missing (D55)."""
from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Generic, TypeVar
from uuid import UUID

import asyncpg
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from core.clock import warranty_until
from core.dependencies import BranchDep, ManagerDep, StaffDep
from core.modules import require_module
from core.tenant_context import TenantCtxDep
from services import serials
from services.stock import lock_levels, lock_products

router = APIRouter(prefix="/v1/tenant/serials", tags=["serials"], dependencies=[require_module("inventory")])

_PAGE = 50
T = TypeVar("T")
PageNo = Annotated[int, Query(ge=1, le=10000)]
Numbers = Annotated[list[str], Field(min_length=1, max_length=1000)]


class Page(BaseModel, Generic[T]):
    items: list[T]
    has_more: bool


class SerialOut(BaseModel):
    id: UUID
    serial_no: str
    status: str
    product_id: UUID
    sku: str
    name_en: str
    name_bn: str
    branch_name: str
    # The sale that holds it now.
    invoice_id: UUID | None = None
    invoice_no: str | None = None
    sold_at: datetime | None = None
    customer_name: str | None = None
    warranty_until: date | None = None


class SerialEvent(BaseModel):
    kind: str
    at: datetime
    branch_name: str | None = None
    invoice_id: UUID | None = None
    invoice_no: str | None = None
    customer_name: str | None = None
    po_no: str | None = None
    # Only for the roles that may see suppliers.
    supplier_name: str | None = None
    note: str | None = None


class SerialHistory(SerialOut):
    events: list[SerialEvent]


class MissingLine(BaseModel):
    line_id: UUID
    invoice_id: UUID
    invoice_no: str
    sold_at: datetime
    customer_name: str | None = None
    product_id: UUID
    sku: str
    name_en: str
    name_bn: str
    missing: int


class UnnumberedStock(BaseModel):
    product_id: UUID
    branch_id: UUID
    branch_name: str
    sku: str
    name_en: str
    name_bn: str
    quantity: Decimal
    missing: int


class SerialRegister(BaseModel):
    product_id: UUID
    serials: Numbers


class SerialFill(BaseModel):
    serials: Numbers


class SerialRename(BaseModel):
    serial_no: str = Field(min_length=1, max_length=200)


_SELECT = """
    SELECT n.id, n.serial_no, n.status, n.product_id, n.branch_id, p.sku, p.name_en, p.name_bn,
           b.name AS branch_name, i.id AS invoice_id, i.invoice_no, COALESCE(i.issued_at, i.created_at) AS sold_at,
           c.name_en AS customer_name, l.warranty_months
      FROM tenant_data.serial_numbers n
      JOIN tenant_data.products p ON p.id = n.product_id
      JOIN tenant_data.branches b ON b.id = n.branch_id
      LEFT JOIN tenant_data.invoice_lines l ON l.id = n.invoice_line_id
      LEFT JOIN tenant_data.invoices i ON i.id = l.invoice_id
      LEFT JOIN tenant_data.customers c ON c.id = i.customer_id
"""


def _out(row) -> dict:
    months = row["warranty_months"]
    return {**dict(row), "warranty_until": warranty_until(row["sold_at"], months) if months else None}


def _page(rows, of=dict) -> dict:
    return {"items": [of(r) for r in rows[:_PAGE]], "has_more": len(rows) > _PAGE}


def _like(text: str) -> str:
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


@router.get("", response_model=Page[SerialOut])
async def search_serials(
    ctx: TenantCtxDep, _auth: StaffDep, branch: BranchDep,
    q: str = Query("", max_length=60), product_id: UUID | None = None, in_stock: bool = False, page: PageNo = 1,
):
    """Numbers that contain the text. `in_stock` with a product: what can be sold at the chosen branch."""
    async with ctx.transaction() as conn:
        only = await branch.resolve(conn) if in_stock else await branch.limited_to(conn)
        rows = await conn.fetch(
            f"""{_SELECT}
            WHERE ($1::uuid IS NULL OR n.branch_id = $1) AND ($2::uuid IS NULL OR n.product_id = $2)
              AND (NOT $3 OR n.status = 'in_stock') AND n.serial_no LIKE '%' || $4 || '%'
            ORDER BY n.serial_no, n.id LIMIT {_PAGE + 1} OFFSET $5
            """,
            only, product_id, in_stock, _like("".join(q.split()).upper()), (page - 1) * _PAGE,
        )
    return _page(rows, _out)


@router.get("/missing", response_model=Page[MissingLine])
async def list_missing(ctx: TenantCtxDep, _auth: StaffDep, branch: BranchDep, page: PageNo = 1):
    """Sales of marked products whose number was not given, such as a sale of an old till."""
    async with ctx.transaction() as conn:
        rows = await conn.fetch(
            f"""
            SELECT l.id AS line_id, i.id AS invoice_id, i.invoice_no, COALESCE(i.issued_at, i.created_at) AS sold_at,
                   c.name_en AS customer_name, p.id AS product_id, p.sku, p.name_en, p.name_bn,
                   l.serials_missing AS missing
              FROM tenant_data.invoice_lines l
              JOIN tenant_data.invoices i ON i.id = l.invoice_id
              JOIN tenant_data.products p ON p.id = l.product_id
              LEFT JOIN tenant_data.customers c ON c.id = i.customer_id
             WHERE l.serials_missing > 0 AND ($1::uuid IS NULL OR i.branch_id = $1)
             ORDER BY sold_at DESC, l.id LIMIT {_PAGE + 1} OFFSET $2
            """,
            await branch.limited_to(conn), (page - 1) * _PAGE,
        )
    return _page(rows)


@router.get("/unnumbered", response_model=Page[UnnumberedStock])
async def list_unnumbered(ctx: TenantCtxDep, _auth: StaffDep, branch: BranchDep, page: PageNo = 1):
    """Pieces of marked products that are in stock without a number."""
    async with ctx.transaction() as conn:
        rows = await conn.fetch(
            f"""
            SELECT p.id AS product_id, s.branch_id, b.name AS branch_name, p.sku, p.name_en, p.name_bn,
                   s.quantity, (s.quantity - n.numbered)::int AS missing
              FROM tenant_data.stock_levels s
              JOIN tenant_data.products p ON p.id = s.product_id AND p.has_serials AND p.is_active
              JOIN tenant_data.branches b ON b.id = s.branch_id
             CROSS JOIN LATERAL (
                   SELECT count(*) AS numbered FROM tenant_data.serial_numbers
                    WHERE product_id = s.product_id AND branch_id = s.branch_id AND status = 'in_stock') n
             WHERE s.quantity > n.numbered AND ($1::uuid IS NULL OR s.branch_id = $1)
             ORDER BY p.sku, b.name, s.branch_id LIMIT {_PAGE + 1} OFFSET $2
            """,
            await branch.limited_to(conn), (page - 1) * _PAGE,
        )
    return _page(rows)


@router.get("/{serial_id}", response_model=SerialHistory)
async def serial_history(ctx: TenantCtxDep, serial_id: UUID, auth: StaffDep, branch: BranchDep):
    async with ctx.transaction() as conn:
        only = await branch.limited_to(conn)
        row = await conn.fetchrow(f"{_SELECT} WHERE n.id = $1 AND ($2::uuid IS NULL OR n.branch_id = $2)", serial_id, only)
        if row is None:
            raise HTTPException(status_code=404, detail="Serial number not found")
        events = await conn.fetch(
            """
            SELECT e.kind, e.at, e.note, b.name AS branch_name, i.id AS invoice_id, i.invoice_no,
                   c.name_en AS customer_name, o.po_no, CASE WHEN $2 THEN s.name_en END AS supplier_name
              FROM tenant_data.serial_events e
              LEFT JOIN tenant_data.branches b ON b.id = e.branch_id
              LEFT JOIN tenant_data.invoice_lines l ON l.id = e.invoice_line_id
              LEFT JOIN tenant_data.invoices i ON i.id = l.invoice_id
              LEFT JOIN tenant_data.customers c ON c.id = i.customer_id
              LEFT JOIN tenant_data.stock_transactions t ON t.id = e.stock_transaction_id
              LEFT JOIN tenant_data.purchase_orders o ON o.id = t.reference_id AND t.reference_type = 'po'
              LEFT JOIN tenant_data.suppliers s ON s.id = o.supplier_id
             WHERE e.serial_id = $1 ORDER BY e.at, e.id
            """,
            serial_id, auth["role"] != "cashier",
        )
    return {**_out(row), "events": [dict(e) for e in events]}


async def _marked(conn, product_id: UUID) -> None:
    """Lock the product, so no sale or stock change of it runs at the same time."""
    await lock_products(conn, [product_id])
    marked = await conn.fetchval("SELECT has_serials FROM tenant_data.products WHERE id = $1", product_id)
    if marked is None:
        raise HTTPException(status_code=404, detail="Product not found")
    serials.require_marked(marked, ["x"])


@router.post("/register", status_code=201, response_model=Page[SerialOut])
async def register_serials(ctx: TenantCtxDep, body: SerialRegister, _auth: ManagerDep, branch: BranchDep):
    """Give numbers to pieces already in stock, for example after a product is marked."""
    numbers = serials.clean(body.serials)
    if not numbers:
        raise HTTPException(status_code=400, detail="Enter at least one serial number")
    async with ctx.transaction() as conn:
        branch_id = await branch.resolve(conn)
        await _marked(conn, body.product_id)
        stock = (await lock_levels(conn, branch_id, [body.product_id])).get(body.product_id, Decimal(0))
        have = await conn.fetchval(
            "SELECT count(*) FROM tenant_data.serial_numbers"
            " WHERE product_id = $1 AND branch_id = $2 AND status = 'in_stock'",
            body.product_id, branch_id,
        )
        if have + len(numbers) > stock:
            raise HTTPException(status_code=409, detail="There are more serial numbers than pieces in stock")
        await serials.add(conn, ctx, branch_id, body.product_id, numbers, kind="added")
        rows = await conn.fetch(
            f"{_SELECT} WHERE n.product_id = $1 AND n.serial_no = ANY($2::text[]) ORDER BY n.serial_no",
            body.product_id, numbers,
        )
    return {"items": [_out(r) for r in rows], "has_more": False}


@router.post("/lines/{line_id}", status_code=204)
async def fill_missing(ctx: TenantCtxDep, line_id: UUID, body: SerialFill, _auth: ManagerDep):
    """Give a sale the numbers it was made without."""
    numbers = serials.clean(body.serials)
    if not numbers:
        raise HTTPException(status_code=400, detail="Enter at least one serial number")
    async with ctx.transaction() as conn:
        invoice = await conn.fetchrow(
            "SELECT i.id, i.branch_id FROM tenant_data.invoices i WHERE i.id ="
            " (SELECT invoice_id FROM tenant_data.invoice_lines WHERE id = $1) FOR UPDATE",
            line_id,
        )
        if invoice is None:
            raise HTTPException(status_code=404, detail="Sale not found")
        line = await conn.fetchrow(
            "SELECT product_id, serials_missing FROM tenant_data.invoice_lines WHERE id = $1", line_id
        )
        if len(numbers) > line["serials_missing"]:
            raise HTTPException(status_code=409, detail="There are more serial numbers than pieces")
        await _marked(conn, line["product_id"])
        await serials.sell(
            conn, ctx, invoice["branch_id"], line["product_id"], line_id, Decimal(len(numbers)), numbers, fill=True
        )


async def _locked(conn, serial_id: UUID):
    """The number, with its bill (when sold) and its product locked in that order."""
    async def read():
        return await conn.fetchrow(
            "SELECT n.*, l.invoice_id FROM tenant_data.serial_numbers n"
            " LEFT JOIN tenant_data.invoice_lines l ON l.id = n.invoice_line_id WHERE n.id = $1",
            serial_id,
        )

    seen = await read()
    if seen is None:
        raise HTTPException(status_code=404, detail="Serial number not found")
    if seen["invoice_id"]:
        await conn.execute("SELECT 1 FROM tenant_data.invoices WHERE id = $1 FOR UPDATE", seen["invoice_id"])
    await lock_products(conn, [seen["product_id"]])
    row = await read()
    if row["invoice_id"] != seen["invoice_id"]:
        raise HTTPException(status_code=409, detail="This serial number was just changed. Try again")
    return row


@router.patch("/{serial_id}", status_code=204)
async def rename_serial(ctx: TenantCtxDep, serial_id: UUID, body: SerialRename, _auth: ManagerDep):
    """Correct a number that was typed wrong. The bill that holds it is corrected too."""
    numbers = serials.clean([body.serial_no])
    if not numbers:
        raise HTTPException(status_code=400, detail="Enter at least one serial number")
    async with ctx.transaction() as conn:
        row = await _locked(conn, serial_id)
        if row["serial_no"] == numbers[0]:
            return
        try:
            await conn.execute(
                "UPDATE tenant_data.serial_numbers SET serial_no = $2, updated_at = now() WHERE id = $1",
                serial_id, numbers[0],
            )
        except asyncpg.UniqueViolationError:
            raise HTTPException(status_code=409, detail="This serial number is already used")
        if row["invoice_line_id"]:
            await conn.execute(
                "UPDATE tenant_data.invoice_lines SET serials = array_replace(serials, $2::text, $3::text) WHERE id = $1",
                row["invoice_line_id"], row["serial_no"], numbers[0],
            )
        await serials.log(conn, ctx, [serial_id], "renamed", note=row["serial_no"])


@router.post("/{serial_id}/take-off", status_code=204)
async def take_off(ctx: TenantCtxDep, serial_id: UUID, _auth: ManagerDep):
    """Take a number entered by mistake off the stock. The quantity does not change."""
    async with ctx.transaction() as conn:
        row = await _locked(conn, serial_id)
        if row["status"] != "in_stock":
            raise HTTPException(status_code=409, detail="This serial number is not in stock")
        await serials.take(conn, row["branch_id"], row["product_id"], [row["serial_no"]])
        await serials.log(conn, ctx, [serial_id], "taken_off")
