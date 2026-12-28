from __future__ import annotations

from pydantic import BaseModel


class ImportCount(BaseModel):
    new: int
    # The shop has this SKU or code already. It is left as it is.
    skipped: int


class RowError(BaseModel):
    sheet: str
    # The row number as Excel shows it.
    row: int
    column: str
    message: str


class ImportReport(BaseModel):
    dry_run: bool
    saved: bool
    products: ImportCount
    customers: ImportCount
    suppliers: ImportCount
    errors: list[RowError]
