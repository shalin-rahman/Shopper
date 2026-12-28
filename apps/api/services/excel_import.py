"""Products, customers and suppliers from the shop's own Excel file (D11): a template, then all or nothing."""

from __future__ import annotations

import io
import re
import zipfile
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from types import SimpleNamespace
from uuid import UUID, uuid4

from fastapi import HTTPException
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font
from openpyxl.utils import get_column_letter

from core.clock import shop_today
from core.dependencies import BranchChoice
from core.tax_numbers import _BANGLA, tax_number
from services.ledger import EQUITY, INVENTORY, ZERO, post
from services.party import CUSTOMER, SUPPLIER, write_opening_due
from services.stock import record_movement
from services.units import check_qty
from utils.codes import barcode_for_sku, qr_payload_for_product

MAX_BYTES = 1024 * 1024
MAX_ROWS = 2000
# The row in the template that shows how to fill it. Its first cell is this, so it is never imported.
EXAMPLE = "EXAMPLE"
_MAX_UNPACKED = 30 * 1024 * 1024
_SCIENTIFIC = re.compile(r"[0-9]+(\.[0-9]+)?[eE]\+?[0-9]+")
_MONEY_LIMIT = Decimal(10) ** 12

# key, header in English, header in Bangla, the example, kept as text by Excel
_PRODUCT_COLUMNS = (
    ("sku", "SKU", "পণ্য কোড", EXAMPLE, True),
    ("name_en", "Name (English)", "নাম (ইংরেজি)", "Rice", False),
    ("name_bn", "Name (Bangla)", "নাম (বাংলা)", "চাল", False),
    ("category", "Category", "ক্যাটাগরি", "Grocery", False),
    ("unit", "Unit", "একক", "kg", False),
    ("buy_price", "Buying price", "ক্রয়মূল্য", 60, False),
    ("sell_price", "Selling price", "বিক্রয়মূল্য", 70, False),
    ("vat_rate_pct", "VAT rate %", "ভ্যাট হার %", 0, False),
    ("barcode", "Barcode", "বারকোড", "8901234567890", True),
    ("reorder_level", "Reorder level", "পুনরায় অর্ডারের সীমা", 5, False),
    ("stock", "Opening stock", "প্রারম্ভিক স্টক", 25.5, False),
    ("branch", "Branch", "শাখা", None, False),
)
_PARTY_COLUMNS = (
    ("code", "Code", "কোড", EXAMPLE, True),
    ("name_en", "Name (English)", "নাম (ইংরেজি)", "Karim Store", False),
    ("name_bn", "Name (Bangla)", "নাম (বাংলা)", "করিম স্টোর", False),
    ("phone", "Phone", "ফোন", "01712345678", True),
    ("address", "Address", "ঠিকানা", "Munshiganj", False),
    ("bin", "BIN", "বিআইএন", None, True),
    ("opening_due", "Opening due", "প্রারম্ভিক বাকি", 500, False),
)
SHEETS = {"Products": _PRODUCT_COLUMNS, "Customers": _PARTY_COLUMNS, "Suppliers": _PARTY_COLUMNS}


def _header(column: tuple) -> str:
    return f"{column[1]} / {column[2]}"


def template() -> bytes:
    book = Workbook()
    book.remove(book.active)
    for name, columns in SHEETS.items():
        sheet = book.create_sheet(name)
        sheet.append([_header(c) for c in columns])
        sheet.append([c[3] for c in columns])
        sheet.freeze_panes = "A3"
        for index, column in enumerate(columns, start=1):
            letter = get_column_letter(index)
            sheet.column_dimensions[letter].width = 22
            if column[4]:
                # Else Excel drops the leading 0 of a phone and shortens a long barcode.
                sheet.column_dimensions[letter].number_format = "@"
                sheet.cell(2, index).number_format = "@"
            sheet.cell(1, index).font = Font(bold=True)
            sheet.cell(1, index).alignment = Alignment(wrap_text=True)
    out = io.BytesIO()
    book.save(out)
    return out.getvalue()


def _refuse(detail: str) -> HTTPException:
    return HTTPException(status_code=422, detail=detail)


def read_workbook(data: bytes) -> dict[str, list[tuple[int, dict]]]:
    """The filled rows of each sheet with their row numbers in Excel."""
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            if sum(part.file_size for part in archive.infolist()) > _MAX_UNPACKED:
                raise _refuse("The file is too large")
        book = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
        if not set(SHEETS) & set(book.sheetnames):
            raise _refuse("Use the template: it has the sheets Products, Customers and Suppliers")
        return {name: _read_sheet(book[name], name) if name in book.sheetnames else [] for name in SHEETS}
    except HTTPException:
        raise
    except Exception:
        raise _refuse("The file cannot be read as an Excel (.xlsx) file")


def _read_sheet(sheet, name: str) -> list[tuple[int, dict]]:
    # Some programs write a wrong size into the file.
    sheet.reset_dimensions()
    keys_by_header = {c[1].lower(): c[0] for c in SHEETS[name]}
    keys: list[str | None] = []
    rows: list[tuple[int, dict]] = []
    for number, cells in enumerate(sheet.iter_rows(values_only=True), start=1):
        if number == 1:
            keys = [keys_by_header.get(str(v or "").split(" / ")[0].strip().lower()) for v in cells]
            if SHEETS[name][0][0] not in keys:
                raise _refuse(f"The {name} sheet has no {SHEETS[name][0][1]} column. Use the template")
            continue
        if number > MAX_ROWS * 10:
            raise _refuse(f"The {name} sheet has more than {MAX_ROWS} rows")
        row = {key: value for key, value in zip(keys, cells, strict=False) if key and value not in (None, "")}
        if not row or str(row.get(SHEETS[name][0][0], "")).strip().upper() == EXAMPLE:
            continue
        if len(rows) == MAX_ROWS:
            raise _refuse(f"The {name} sheet has more than {MAX_ROWS} rows")
        rows.append((number, row))
    return rows


class _Row:
    def __init__(self, sheet: str, line: int, cells: dict, errors: list):
        self.sheet, self.line, self.cells, self.errors = sheet, line, cells, errors
        self.ok = True

    def fail(self, key: str, message: str) -> None:
        column = next(c for c in SHEETS[self.sheet] if c[0] == key)
        self.errors.append({"sheet": self.sheet, "row": self.line, "column": _header(column), "message": message})
        self.ok = False

    def text(self, key: str, max_length: int = 500) -> str | None:
        value = self.cells.get(key)
        if value is None:
            return None
        # A code typed as a number comes as 1001 or 1001.0.
        if isinstance(value, float):
            value = int(value) if value.is_integer() and abs(value) < 1e15 else format(value, ".15g")
        text = str(value).replace("\x00", "").strip()
        if len(text) > max_length:
            self.fail(key, f"At most {max_length} characters")
        return text or None

    def number(self, key: str) -> Decimal | None:
        value = self.cells.get(key)
        if value is None:
            return None
        if isinstance(value, float):
            # Drops the noise of a formula, as in 0.30000000000000004.
            value = format(value, ".15g")
        try:
            number = Decimal(str(value).translate(_BANGLA).replace(",", "").strip())
        except InvalidOperation:
            self.fail(key, "Not a number")
            return None
        if not number.is_finite() or number < 0 or number >= _MONEY_LIMIT:
            self.fail(key, "The number must be 0 or more, and not too large")
            return None
        return number

    def money(self, key: str) -> Decimal | None:
        number = self.number(key)
        return None if number is None else number.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def names(self) -> tuple[str, str]:
        en, bn = self.text("name_en"), self.text("name_bn")
        if not (en or bn):
            self.fail("name_en", "A name is needed")
        return en or bn or "", bn or en or ""

    def phone(self) -> str | None:
        text = self.text("phone", 40)
        if not text:
            return None
        text = text.translate(_BANGLA)
        compact = re.sub(r"[\s-]", "", text)
        # Excel drops the leading 0.
        return f"0{compact}" if re.fullmatch(r"1[0-9]{9}", compact) else text

    def barcode(self) -> str | None:
        text = self.text("barcode", 64)
        if not text:
            return None
        text = text.translate(_BANGLA)
        if _SCIENTIFIC.fullmatch(text):
            self.fail("barcode", "Excel shortened this barcode. Format the column as text and type it again")
        elif not (text.isascii() and text.isprintable()):
            self.fail("barcode", "A barcode has English letters and digits only")
        return text


def _unique(row: _Row, key: str, value: str | None, seen: set[str]) -> None:
    if not value:
        row.fail(key, "This is needed")
    elif value in seen:
        row.fail(key, f"{value} is in the file twice")
    else:
        seen.add(value)


async def _products(conn, rows, errors) -> tuple[list[SimpleNamespace], int]:
    """The products to add, and how many the shop has already."""
    have = {r["sku"] for r in await conn.fetch("SELECT sku FROM tenant_data.products")}
    taken = {
        r["barcode"]: r["sku"] for r in await conn.fetch(
            "SELECT barcode, sku FROM tenant_data.products WHERE is_active AND barcode IS NOT NULL")
    }
    packs = {
        r["barcode"]: r["sku"] for r in await conn.fetch(
            "SELECT k.barcode, p.sku FROM tenant_data.product_packs k JOIN tenant_data.products p "
            "ON p.id = k.product_id WHERE k.is_active AND k.barcode IS NOT NULL")
    }
    taken.update(packs)
    branches = {}
    for b in await conn.fetch("SELECT id, name, code FROM tenant_data.branches WHERE is_active"):
        branches[b["name"].strip().casefold()] = branches[b["code"].strip().casefold()] = b["id"]

    new, skipped, seen, barcodes = [], 0, set(), set()
    for number, cells in rows:
        row = _Row("Products", number, cells, errors)
        sku = row.text("sku", 128)
        _unique(row, "sku", sku, seen)
        if row.ok and sku in have:
            skipped += 1
            continue
        name_en, name_bn = row.names()
        item = SimpleNamespace(
            sku=sku, name_en=name_en, name_bn=name_bn, category=row.text("category", 200),
            unit=row.text("unit", 32) or "pcs", buy_price=row.money("buy_price"),
            sell_price=row.money("sell_price"), vat=row.money("vat_rate_pct") or ZERO,
            barcode=row.barcode(), reorder_level=row.number("reorder_level"), stock=row.number("stock") or ZERO,
            branch_id=None,
        )
        if item.vat > 100:
            row.fail("vat_rate_pct", "At most 100")
        for key, qty in (("stock", item.stock), ("reorder_level", item.reorder_level)):
            if qty is not None:
                try:
                    check_qty(item.unit, qty)
                except ValueError as exc:
                    row.fail(key, str(exc))
        if item.stock and cells.get("buy_price") is None:
            row.fail("buy_price", "Opening stock needs a buying price")
        branch = row.text("branch", 200)
        if branch:
            item.branch_id = branches.get(branch.casefold())
            if item.branch_id is None:
                row.fail("branch", f"There is no branch {branch}")
        if item.barcode:
            if item.barcode in taken:
                row.fail("barcode", f"The barcode is already used by {taken[item.barcode]}")
            elif item.barcode in barcodes:
                row.fail("barcode", f"{item.barcode} is in the file twice")
            barcodes.add(item.barcode)
        elif sku and barcode_for_sku(sku) in packs:
            row.fail("barcode", f"The barcode made from the SKU is used by a pack of {packs[barcode_for_sku(sku)]}")
        if row.ok:
            new.append(item)
    return new, skipped


async def _parties(conn, sheet: str, rows, errors) -> tuple[list[SimpleNamespace], int]:
    have = {r["code"] for r in await conn.fetch(f"SELECT code FROM tenant_data.{sheet.lower()}")}
    new, skipped, seen = [], 0, set()
    for number, cells in rows:
        row = _Row(sheet, number, cells, errors)
        code = row.text("code", 32)
        _unique(row, "code", code, seen)
        if row.ok and code in have:
            skipped += 1
            continue
        name_en, name_bn = row.names()
        try:
            bin_number = tax_number("BIN", row.text("bin", 40))
        except ValueError as exc:
            row.fail("bin", str(exc))
            bin_number = None
        item = SimpleNamespace(
            code=code, name_en=name_en, name_bn=name_bn, phone=row.phone(), address=row.text("address"),
            bin=bin_number, due=row.money("opening_due") or ZERO,
        )
        if row.ok:
            new.append(item)
    return new, skipped


async def _category(conn, ctx, name: str, known: dict[str, UUID]) -> UUID:
    key = name.casefold()
    if key not in known:
        slug = "-".join(name.lower().split())
        known[key] = await conn.fetchval(
            "INSERT INTO tenant_data.product_categories (tenant_id, name_en, name_bn, slug) "
            "VALUES ($1, $2, $2, $3) ON CONFLICT (tenant_id, slug) DO NOTHING RETURNING id",
            ctx.tenant_id, name, slug,
        ) or await conn.fetchval("SELECT id FROM tenant_data.product_categories WHERE slug = $1", slug)
    return known[key]


async def _add_products(conn, ctx, settings, products) -> tuple[int, dict[UUID, Decimal]]:
    """How many were added, and the worth of their opening stock at each branch."""
    categories: dict[str, UUID] = {}
    for c in await conn.fetch("SELECT id, name_en, name_bn FROM tenant_data.product_categories"):
        categories[c["name_en"].casefold()] = categories[c["name_bn"].casefold()] = c["id"]
    main = None
    added, worth = 0, {}
    for p in products:
        category_id = await _category(conn, ctx, p.category, categories) if p.category else None
        product_id = await conn.fetchval(
            """
            INSERT INTO tenant_data.products (
                tenant_id, category_id, sku, name_en, name_bn, unit, buy_price, sell_price, vat_rate_pct,
                barcode, qr_payload, stock_quantity, reorder_level
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, 0, $12)
            ON CONFLICT (tenant_id, sku) DO NOTHING RETURNING id
            """,
            ctx.tenant_id, category_id, p.sku, p.name_en, p.name_bn, p.unit, p.buy_price, p.sell_price, p.vat,
            p.barcode or barcode_for_sku(p.sku),
            qr_payload_for_product(settings.storefront_public_base_url or "", ctx.subdomain, p.sku),
            p.reorder_level,
        )
        if product_id is None:
            continue
        added += 1
        if p.stock:
            branch_id = p.branch_id
            if branch_id is None:
                branch_id = main = main or await BranchChoice(None).resolve(conn)
            movement = await record_movement(
                conn, ctx, branch_id, product_id, "in", p.stock, "manual", None, "Initial stock",
                unit_cost=p.buy_price, reason_code="opening",
            )
            worth[branch_id] = worth.get(branch_id, ZERO) + movement["quantity"] * (movement["unit_cost"] or ZERO)
    return added, worth


async def _add_parties(conn, ctx, party, rows, uid: UUID) -> int:
    """Customers or suppliers, each with what is owed from before."""
    address = "billing_address_en, billing_address_bn" if party is CUSTOMER else "address"
    values = "$7, $7" if party is CUSTOMER else "$7"
    added = 0
    for r in rows:
        party_id = await conn.fetchval(
            f"""
            INSERT INTO tenant_data.{party.table} (tenant_id, code, name_en, name_bn, phone, bin, {address})
            VALUES ($1, $2, $3, $4, $5, $6, {values})
            ON CONFLICT (tenant_id, code) DO NOTHING RETURNING id
            """,
            ctx.tenant_id, r.code, r.name_en, r.name_bn, r.phone, r.bin, r.address,
        )
        if party_id is None:
            continue
        added += 1
        if r.due:
            body = SimpleNamespace(amount=r.due, previous=ZERO, as_of=None, request_id=uuid4())
            await write_opening_due(conn, ctx, party, party_id, body, BranchChoice(None), uid)
    return added


async def run_import(conn, ctx, settings, uid: UUID, sheets: dict, dry_run: bool) -> dict:
    """Check every row. Write only when asked to and no row is wrong; the caller holds the transaction."""
    errors: list[dict] = []
    products, products_skipped = await _products(conn, sheets["Products"], errors)
    customers, customers_skipped = await _parties(conn, "Customers", sheets["Customers"], errors)
    suppliers, suppliers_skipped = await _parties(conn, "Suppliers", sheets["Suppliers"], errors)
    report = {
        "dry_run": dry_run,
        "saved": False,
        "products": {"new": len(products), "skipped": products_skipped},
        "customers": {"new": len(customers), "skipped": customers_skipped},
        "suppliers": {"new": len(suppliers), "skipped": suppliers_skipped},
        "errors": errors,
    }
    if dry_run or errors:
        return report

    added, worth = await _add_products(conn, ctx, settings, products)
    counts = {
        "products": added,
        "customers": await _add_parties(conn, ctx, CUSTOMER, customers, uid),
        "suppliers": await _add_parties(conn, ctx, SUPPLIER, suppliers, uid),
    }
    # Added meanwhile by someone else: skipped, like the ones found above.
    for name, count in counts.items():
        report[name]["skipped"] += report[name]["new"] - count
        report[name]["new"] = count
    # One journal for the whole file, last, as every posting.
    await post(
        conn, ctx, ref_type="stock_opening", ref_id=uuid4(), entry_date=shop_today(), created_by=uid,
        lines=[
            line for branch_id, amount in worth.items() for line in (
                (INVENTORY, amount, ZERO, "Opening stock from an Excel file", branch_id),
                (EQUITY, ZERO, amount, "Opening stock from an Excel file", branch_id),
            )
        ],
    )
    report["saved"] = True
    return report
