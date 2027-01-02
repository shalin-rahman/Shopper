import hashlib
import json
import logging
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Query, Response
from fastapi.encoders import jsonable_encoder
from pydantic import AliasChoices, BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator

from core.modules import require_pos_module
from core.clock import sale_time, shop_now
from core.tax_numbers import HIGH_VALUE
from core.tenant_context import TenantCtxDep
from core.dependencies import MANAGER_ROLES, BranchDep, StaffDep
from routers.shifts import mark_late
from services import serials
from services.buyer import link_customer
from services.invoice_lines import _split_discount, share_discount
from services.ledger import RECEIVABLE, post_money, post_sale
from services.packs import check_count, piece_price
from services.party import CUSTOMER, credit_exceeded, lock_customers, parties_with_dues, party_with_dues
from services.shop_print import till_papers
from services.stock import lock_levels, lock_products, record_movement
from services.units import QTY_LIMIT, allows_decimal, check_qty, line_money, round_bill, shop_rounding

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/v1/tenant/pos", tags=["pos"])


class OfflinePunchLine(BaseModel):
    product_id: UUID = Field(validation_alias=AliasChoices("productId", "product_id"))
    product_name: str = Field(..., min_length=1, validation_alias=AliasChoices("productName", "product_name"))
    quantity: Decimal = Field(..., gt=0, lt=QTY_LIMIT)
    unit_price: Decimal = Field(..., gt=0, validation_alias=AliasChoices("unitPrice", "unit_price"))
    vat_rate_pct: Decimal = Field(default=Decimal("0"), ge=0, validation_alias=AliasChoices("vatRatePct", "vat_rate_pct"))
    vat_amount: Decimal = Field(default=Decimal("0"), ge=0, validation_alias=AliasChoices("vatAmount", "vat_amount"))

    # Sold by pack: `quantity` still counts base units, and the money comes from the pack's price.
    pack_id: UUID | None = Field(default=None, validation_alias=AliasChoices("packId", "pack_id"))
    pack_qty: Decimal | None = Field(default=None, gt=0, validation_alias=AliasChoices("packQty", "pack_qty"))
    pack_price: Decimal | None = Field(default=None, gt=0, validation_alias=AliasChoices("packPrice", "pack_price"))

    # As printed on the till's receipt, 0 for none. An older till leaves it out: then the product's is used.
    warranty_months: int | None = Field(
        default=None, ge=0, le=600, validation_alias=AliasChoices("warrantyMonths", "warranty_months")
    )
    # Numbers of the pieces sold. An older till, or a cashier in a hurry, leaves them out.
    serials: list[str] | None = None

    model_config = ConfigDict(populate_by_name=True)

    @model_validator(mode="after")
    def whole_packs(self):
        given = [value is not None for value in (self.pack_id, self.pack_qty, self.pack_price)]
        if any(given) and not all(given):
            raise ValueError("A pack needs packId, packQty and packPrice")
        if self.pack_id:
            check_count(self.pack_qty)
            if self.pack_factor <= 1 or self.pack_factor * self.pack_qty != self.quantity:
                raise ValueError("The quantity does not match the number of packs")
        return self

    @property
    def pack_factor(self) -> Decimal | None:
        """As the till knew it. The goods are sold, so a pack changed since then does not matter."""
        return round(self.quantity / self.pack_qty, 4) if self.pack_qty else None

    @property
    def stored_price(self) -> Decimal:
        return piece_price(self.pack_price, self.pack_factor) if self.pack_id else self.unit_price

    def amount(self, decimals: int = 2) -> Decimal:
        """Before VAT."""
        if self.pack_id:
            return line_money(self.pack_qty, self.pack_price, decimals)
        return line_money(self.quantity, self.unit_price, decimals)

    def line_total(self, decimals: int = 2) -> Decimal:
        return self.amount(decimals) + self.vat_amount


class OfflinePunchOrder(BaseModel):
    id: UUID | str = Field(...)
    order_number: str = Field(..., min_length=1, validation_alias=AliasChoices("orderNumber", "order_number"))
    total: Decimal = Field(..., ge=0)
    subtotal: Decimal = Field(..., ge=0)
    discount: Decimal = Field(default=Decimal("0"), ge=0)
    tax_amount: Decimal = Field(default=Decimal("0"), ge=0, validation_alias=AliasChoices("taxAmount", "tax_amount"))
    amount_paid: Decimal | None = Field(
        default=None,
        ge=0,
        max_digits=18,
        decimal_places=2,
        validation_alias=AliasChoices("amountPaid", "amount_paid"),
    )
    # The till's customer, when one was chosen. The sale is then theirs, and may count against their limit.
    customer_id: UUID | None = Field(default=None, validation_alias=AliasChoices("customerId", "customer_id"))
    # Added at the till, perhaps offline: the id is the till's own, and the customer may not exist yet.
    new_customer: bool = Field(default=False, validation_alias=AliasChoices("newCustomer", "new_customer"))
    customer_name: str | None = Field(default=None, validation_alias=AliasChoices("customerName", "customer_name"))
    customer_phone: str | None = Field(default=None, validation_alias=AliasChoices("customerPhone", "customer_phone"))
    payment_method: Literal["cash", "bkash", "nagad", "rocket", "bank", "card", "credit", "other"] = Field(
        default="cash",
        validation_alias=AliasChoices("paymentMethod", "payment_method"),
    )
    # How the till rounded this sale. It is checked against these, not against the shop's setting, which
    # may have changed since the sale. A till that does not know them rounds to whole paisa.
    line_decimals: int = Field(default=2, ge=0, le=2, validation_alias=AliasChoices("lineDecimals", "line_decimals"))
    total_decimals: int = Field(default=2, ge=0, le=2, validation_alias=AliasChoices("totalDecimals", "total_decimals"))
    rounding: Decimal = Decimal("0")
    # Set by a till that works VAT out after the bill discount (D44). Older tills do not send it.
    vat_after_discount: bool = Field(
        default=False, validation_alias=AliasChoices("vatAfterDiscount", "vat_after_discount")
    )
    # The till's prices held the VAT when it made this sale. Its amounts are then as typed, with VAT inside.
    prices_include_vat: bool = Field(
        default=False, validation_alias=AliasChoices("pricesIncludeVat", "prices_include_vat")
    )
    items: list[OfflinePunchLine] = Field(default_factory=list)
    notes: str | None = None
    created_at: datetime | None = Field(default=None, validation_alias=AliasChoices("createdAt", "created_at"))
    # The staff member who made the sale: another one may be signed in when the till syncs.
    sold_by: UUID | None = Field(default=None, validation_alias=AliasChoices("soldBy", "sold_by"))

    # The till's cash shift, when one was open. It is kept only if it is the seller's own.
    shift_id: UUID | None = Field(default=None, validation_alias=AliasChoices("shiftId", "shift_id"))

    model_config = ConfigDict(populate_by_name=True)

    @field_validator("sold_by", "shift_id", mode="before")
    @classmethod
    def known_form(cls, value: Any) -> UUID | None:
        """The goods are sold: a wrong id only means that the sale goes to whoever syncs it."""
        try:
            return UUID(str(value))
        except ValueError:
            return None

    @property
    def order_id(self) -> str:
        return str(self.id)

    @property
    def item_total(self) -> Decimal:
        return sum((item.line_total(self.line_decimals) for item in self.items), Decimal("0"))

    @property
    def collected_amount(self) -> Decimal:
        return self.amount_paid if self.amount_paid is not None else Decimal("0")

    def discount_shares(self) -> list[Decimal]:
        """Each item's share of the bill discount, by the rule this till's VAT follows."""
        amounts = [item.amount(self.line_decimals) for item in self.items]
        if self.vat_after_discount:
            return share_discount(amounts, self.discount)
        # An older till, VAT on the full value: split as before, the last line takes the remainder.
        return _split_discount(amounts, self.discount)

    def stored_lines(self) -> list[tuple[Decimal, Decimal]]:
        """Each item's amount before VAT and its share of the discount, in the same terms."""
        lines = []
        for item, share in zip(self.items, self.discount_shares(), strict=True):
            amount = item.amount(self.line_decimals)
            if self.prices_include_vat:
                held = (amount * item.vat_rate_pct / (Decimal("100") + item.vat_rate_pct)).quantize(
                    Decimal("0.01"), rounding=ROUND_HALF_UP
                )
                net = amount - held
                lines.append((net, net - (amount - share - item.vat_amount)))
            else:
                lines.append((amount, share))
        return lines

    @model_validator(mode="after")
    def validate_totals(self):
        if self.items and self.subtotal < Decimal("0"):
            raise ValueError("subtotal must be non-negative")
        if self.total == 0 and self.rounding == 0:
            raise ValueError("total must be greater than 0")
        if self.discount > self.subtotal:
            raise ValueError("discount cannot exceed subtotal")
        if self.amount_paid is not None and self.amount_paid > self.total:
            raise ValueError("amount_paid cannot exceed order total")
        if self.payment_method == "credit" and self.collected_amount != 0:
            raise ValueError("credit orders cannot include a collected amount")
        if self.prices_include_vat and not (self.items and self.vat_after_discount):
            raise ValueError("a VAT-inclusive order needs its items, with VAT after the discount")
        if self.items:
            expected_subtotal = sum((item.amount(self.line_decimals) for item in self.items), Decimal("0"))
            if abs(self.subtotal - expected_subtotal) > Decimal("0.01"):
                raise ValueError("subtotal does not match item totals")
            expected_tax = Decimal("0")
            shares = self.discount_shares() if self.vat_after_discount else [Decimal("0")] * len(self.items)
            for item, share in zip(self.items, shares, strict=True):
                taxed = item.amount(self.line_decimals) - share
                base = Decimal("100") + (item.vat_rate_pct if self.prices_include_vat else 0)
                calculated_vat = (taxed * item.vat_rate_pct / base).quantize(
                    Decimal("0.01"), rounding=ROUND_HALF_UP
                )
                if abs(item.vat_amount - calculated_vat) > Decimal("0.01"):
                    raise ValueError(f"VAT amount does not match item VAT rate for {item.product_name}")
                expected_tax += item.vat_amount
            if abs(self.tax_amount - expected_tax) > Decimal("0.01"):
                raise ValueError("tax amount does not match item VAT amounts")
            added_tax = Decimal("0") if self.prices_include_vat else self.tax_amount
            expected_total = (self.subtotal + added_tax) - self.discount
            rounded_total, expected_rounding = round_bill(expected_total, self.total_decimals)
            if self.total_decimals == 2:
                # The total may be 0.01 away from its parts here, as from the first tills.
                expected_rounding = Decimal("0")
                right_total = abs(self.total - expected_total) <= Decimal("0.01")
            else:
                right_total = self.total == rounded_total
            if self.rounding != expected_rounding:
                raise ValueError("rounding does not match the order total")
            if not right_total:
                raise ValueError("total does not match subtotal, tax and discount")
        return self


def parse_offline_punch_orders(payload: list[Any] | None) -> tuple[list[OfflinePunchOrder], list[dict[str, Any]]]:
    parsed: list[OfflinePunchOrder] = []
    rejected: list[dict[str, Any]] = []

    for raw_order in payload or []:
        if not isinstance(raw_order, dict):
            rejected.append({"local_id": None, "error": "Order must be an object"})
            continue

        try:
            order = OfflinePunchOrder.model_validate(raw_order)
        except ValidationError as exc:
            rejected.append({
                "local_id": raw_order.get("id"),
                "error": exc.errors(include_url=False),
            })
            continue

        if not order.items:
            rejected.append({
                "local_id": order.order_id,
                "error": [{"loc": ["items"], "msg": "Order must contain at least one item", "type": "value_error"}],
            })
            continue

        parsed.append(order)

    return parsed, rejected


class _AlreadySyncedOrder(Exception):
    pass


def _clash_number(order_number: str, order_id: str) -> str:
    """The number for a sale whose own number another sale already has.

    Tills repeat numbers. It comes from the order id, so a replay gives the same one.
    """
    return f"{order_number}-{hashlib.sha256(order_id.encode()).hexdigest()[:6]}"


# The start of the oldest transaction still open: what it writes carries that time.
_SYNC_TIME = """
    SELECT COALESCE(MIN(xact_start), now()) FROM pg_stat_activity
    WHERE datname = current_database() AND xact_start IS NOT NULL
"""
# For a product p with its stock row sl at the till's branch; $2 is since.
_PRODUCT_CHANGED = """(p.updated_at >= $2 OR sl.updated_at >= $2 OR EXISTS (
    SELECT 1 FROM tenant_data.product_packs k WHERE k.product_id = p.id AND k.updated_at >= $2))"""
# Itself, a bill of theirs, or money from them.
_CHANGED_CUSTOMERS = """
    SELECT id FROM tenant_data.customers WHERE updated_at >= $1
    UNION SELECT customer_id FROM tenant_data.invoices WHERE updated_at >= $1
    UNION SELECT customer_id FROM tenant_data.customer_collections WHERE created_at >= $1 OR voided_at >= $1
"""


# Above this many, one query for every customer's dues is quicker than one for each.
_DUES_ONE_BY_ONE = 30


async def _sync_customers(conn, since: datetime | None) -> list:
    """All customers, or with since the changed ones. Dues take long to work out, so only for those sent."""
    if since is None:
        return await parties_with_dues(conn, CUSTOMER, "code")
    changed = {r["id"] for r in await conn.fetch(_CHANGED_CUSTOMERS, since)} - {None}  # None: a walk-in bill
    if len(changed) <= _DUES_ONE_BY_ONE:
        rows = [await party_with_dues(conn, CUSTOMER, i) for i in changed]
        return sorted(rows, key=lambda c: c["code"])
    return [c for c in await parties_with_dues(conn, CUSTOMER, "code") if c["id"] in changed]


@router.get("/sync", dependencies=[require_pos_module])
async def pos_sync_data(
    ctx: TenantCtxDep, _auth: StaffDep, branch: BranchDep,
    since: Annotated[datetime | None, Query(description="server_time of the last sync")] = None,
):
    """
    Returns a consolidated payload of products and categories for local mobile caching.
    stock_quantity is what the till's branch holds, 0 when it has no row.
    allow_decimal: sold in parts, up to 3 decimals; all others are sold in whole numbers.
    packs: boxes and the like. One without a sell_price costs its factor times the product's price.
    customers: for picking one at the till; `due` is what they owe now.
    cancelled_invoices: ids of cancelled till sales, so the till stops counting them.
    With since (the server_time of an earlier answer), products, categories and customers hold only
    what changed from then on, and removed holds the ids of what the till should drop.
    """
    # Written here: a whole shop is megabytes, and FastAPI's own pass over it takes longer than the queries.
    body = json.dumps(await sync_payload(ctx, branch, since), default=jsonable_encoder,
                      ensure_ascii=False, separators=(",", ":"))
    return Response(body, media_type="application/json")


async def sync_payload(ctx, branch, since: datetime | None = None) -> dict:
    """What GET /sync answers with."""
    async with ctx.transaction() as conn:
        # Read first. A change that commits during this sync began no earlier, so the next one has it.
        server_time = await conn.fetchval(_SYNC_TIME)
        await conn.execute("SET LOCAL jit = off")  # compiling the dues query costs more than running it
        branch_id = await branch.resolve(conn)
        only_changed, args = ("", ()) if since is None else (" WHERE updated_at >= $1", (since,))
        categories = await conn.fetch(
            "SELECT id, name_en, name_bn FROM tenant_data.product_categories" + only_changed, *args
        )
        sellable = "p.is_active = true AND p.sell_price IS NOT NULL"
        products = await conn.fetch(
            f"""
            SELECT p.id, p.category_id, p.sku, p.name_en, p.name_bn, p.sell_price, p.vat_rate_pct,
                   p.barcode, p.qr_payload, p.brand, p.manufacturer, p.unit, p.size, p.color, p.variant_group,
                   p.reorder_level, p.warranty_months, p.has_serials, COALESCE(sl.quantity, 0) AS stock_quantity
            FROM tenant_data.products p
            LEFT JOIN tenant_data.stock_levels sl ON sl.product_id = p.id AND sl.branch_id = $1
            WHERE {sellable if since is None else f"{sellable} AND {_PRODUCT_CHANGED}"}
            """,
            branch_id, *args,
        )
        packs: dict[UUID, list[dict]] = {}
        for pack in await conn.fetch(
            """
            SELECT id, product_id, name_en, name_bn, factor, sell_price, barcode
            FROM tenant_data.product_packs WHERE is_active ORDER BY factor, name_en
            """
        ):
            packs.setdefault(pack["product_id"], []).append({k: v for k, v in pack.items() if k != "product_id"})
        settings = await conn.fetchrow("SELECT * FROM platform.tenant_settings WHERE tenant_id = $1", ctx.tenant_id)
        own_branch = await conn.fetchrow("SELECT * FROM tenant_data.branches WHERE id = $1", branch_id)
        decimals = await shop_rounding(conn, ctx.tenant_id)
        customers = await _sync_customers(conn, since)
        # Till sales only. With no since all of them: a whole download must not lose an earlier cancellation.
        cancelled = await conn.fetch(
            "SELECT id FROM tenant_data.invoices WHERE status = 'cancelled' AND source_order_id IS NOT NULL"
            + ("" if since is None else " AND updated_at >= $1"), *args
        )
        if since is not None:
            removed = {
                "products": [r["id"] for r in await conn.fetch(
                    f"SELECT p.id FROM tenant_data.products p LEFT JOIN tenant_data.stock_levels sl"
                    f" ON sl.product_id = p.id AND sl.branch_id = $1"
                    f" WHERE NOT ({sellable}) AND {_PRODUCT_CHANGED}", branch_id, since,
                )],
                "categories": [r["record_id"] for r in await conn.fetch(
                    "SELECT record_id FROM tenant_data.audit_log WHERE action = 'DELETE'"
                    " AND table_name = 'tenant_data.product_categories' AND changed_at >= $1", since,
                )],
            }

    return {
        "server_time": server_time,
        **({} if since is None else {"removed": removed}),
        "branch_id": branch_id,
        # The till applies this rate to products that have none of their own.
        "default_vat_rate_pct": settings and settings["default_vat_rate_pct"],
        "sale_line_decimals": decimals.sale_line,
        "prices_include_vat": decimals.prices_include_vat,
        "bill_total_decimals": decimals.bill_total,
        "shop": till_papers(settings, ctx.subdomain or "", own_branch),
        # Empty and not left out, so that a removed QR also goes from the till.
        "bangla_qr": (settings.get("bangla_qr") if settings else None) or "",
        # Above this share of the bill the till asks for a manager.
        "cashier_discount_limit_pct": settings["cashier_discount_limit_pct"] if settings else 5,
        "catalog_note_hours": settings["catalog_note_hours"] if settings else 1,
        "catalog_warn_hours": settings["catalog_warn_hours"] if settings else 24,
        # How long a sale the server has stays on the phone; 0 means for ever.
        "phone_sale_days": settings["phone_sale_days"] if settings else 30,
        # From this total on a sale needs the buyer's number. The law sets it, not the shop.
        "buyer_number_from": HIGH_VALUE,
        "cancelled_invoices": [r["id"] for r in cancelled],
        "customers": [
            {"id": c["id"], "code": c["code"], "name_en": c["name_en"], "name_bn": c["name_bn"],
             "phone": c["phone"], "due": c["total_due"]}
            for c in customers
        ],
        "categories": [dict(c) for c in categories],
        "products": [
            {**dict(p), "allow_decimal": allows_decimal(p["unit"]), "packs": packs.get(p["id"], [])}
            for p in products
        ]
    }

async def _known_by_phone(conn, tenant_id: UUID, orders: list[OfflinePunchOrder]) -> list[OfflinePunchOrder]:
    """Points a till's new customer at the one who already has that phone. Returns those still to be added."""
    new = [order for order in orders if order.new_customer and order.customer_id and order.customer_name]
    if not new:
        return []
    known = {
        row["phone"]: row["id"] for row in await conn.fetch(
            "SELECT phone, id FROM tenant_data.customers WHERE tenant_id = $1 AND phone = ANY($2::text[]) "
            "ORDER BY code DESC",
            tenant_id, [order.customer_phone for order in new if order.customer_phone],
        )
    }
    missing = []
    for order in new:
        if order.customer_phone in known:
            order.customer_id = known[order.customer_phone]
        else:
            missing.append(order)
            if order.customer_phone:
                known[order.customer_phone] = order.customer_id
    return missing


async def _add_customers(conn, tenant_id: UUID, orders: list[OfflinePunchOrder], there: set[UUID]) -> set[UUID]:
    """Adds them after the product locks: the insert is audited, and the audit holds a shop-wide lock."""
    added = set()
    for order in orders:
        if order.customer_id in there or order.customer_id in added:
            continue
        name = order.customer_name.strip()
        made = await conn.fetchval(
            """
            INSERT INTO tenant_data.customers (id, tenant_id, code, name_en, name_bn, phone)
            VALUES ($1, $2, $3, $4, $4, $5)
            ON CONFLICT DO NOTHING
            RETURNING id
            """,
            order.customer_id, tenant_id, f"T{order.customer_id.hex[:15]}", name, order.customer_phone,
        )
        if made:
            added.add(made)
    return added


@router.post("/offline-punch")
async def pos_offline_punch(ctx: TenantCtxDep, body: list[Any], auth: StaffDep, branch: BranchDep):
    """
    Processes a batch of offline-synced orders.
    Orchestrates Invoice -> Stock Transactions -> VAT Register population.
    """
    orders, rejected = parse_offline_punch_orders(body)
    synced_ids: list[str] = []
    server_ids: dict[str, str] = {}

    async with ctx.transaction() as conn:
        branch_id = await branch.resolve(conn)
        added = await _known_by_phone(conn, ctx.tenant_id, orders)
        customers = await lock_customers(conn, [order.customer_id for order in orders if order.customer_id])
        # Every product of the batch, before the first write: the audit trigger then holds a
        # shop-wide lock until commit, and locking more products after it can deadlock.
        await lock_products(conn, [item.product_id for order in orders for item in order.items])
        customers |= await _add_customers(conn, ctx.tenant_id, added, customers)
        sellers = {
            row["id"]: row["role"] for row in await conn.fetch(
                "SELECT id, role FROM tenant_data.staff WHERE tenant_id = $1 AND id = ANY($2::uuid[])",
                ctx.tenant_id, [order.sold_by for order in orders if order.sold_by],
            )
        }
        # Only tills that know about shifts name one.
        shift_ids = [order.shift_id for order in orders if order.shift_id]
        shift_owners = {
            row["id"]: row["staff_id"] for row in await conn.fetch(
                "SELECT id, staff_id FROM tenant_data.shifts WHERE tenant_id = $1 AND id = ANY($2::uuid[])",
                ctx.tenant_id, shift_ids,
            )
        } if shift_ids else {}
        sold_in: set[UUID] = set()
        discount_limit = await conn.fetchval(
            "SELECT cashier_discount_limit_pct FROM platform.tenant_settings WHERE tenant_id = $1", ctx.tenant_id
        )
        for order in orders:
            seller = order.sold_by if order.sold_by in sellers else auth["uid"]
            owner = shift_owners.get(order.shift_id)
            shift_id = order.shift_id if owner and str(owner) == str(seller) else None
            try:
                async with conn.transaction():
                    existing = await conn.fetchrow(
                        """
                        SELECT id, invoice_no
                        FROM tenant_data.invoices
                        WHERE tenant_id = $1 AND source_order_id = $2
                        """,
                        ctx.tenant_id,
                        order.order_id,
                    )
                    if existing:
                        if existing["invoice_no"] not in (
                            order.order_number,
                            _clash_number(order.order_number, order.order_id),
                        ):
                            raise ValueError("This local order ID was already synced with another invoice number")
                        server_ids[order.order_id] = str(existing["id"])
                        raise _AlreadySyncedOrder

                    if order.customer_id and order.customer_id not in customers:
                        raise ValueError("This customer does not exist")
                    unpaid = order.total - order.collected_amount
                    # The goods are already sold, so the sale is marked and never refused.
                    over_limit = bool(order.customer_id) and unpaid > 0 and bool(
                        await credit_exceeded(conn, order.customer_id, unpaid)
                    )

                    invoice_no = order.order_number
                    taken = await conn.fetchrow(
                        """
                        SELECT id FROM tenant_data.invoices
                        WHERE tenant_id = $1 AND invoice_no = $2
                        """,
                        ctx.tenant_id,
                        order.order_number,
                    )
                    if taken:
                        invoice_no = _clash_number(order.order_number, order.order_id)
                    made_at = sale_time(order.created_at)

                    demand_by_product: dict[UUID, Decimal] = {}
                    for item in order.items:
                        demand_by_product[item.product_id] = (
                            demand_by_product.get(item.product_id, 0) + item.quantity
                        )
                    locked_products = await conn.fetch(
                        """
                        SELECT id, is_active, unit, sell_price, has_serials
                        FROM tenant_data.products
                        WHERE id = ANY($1::uuid[])
                        ORDER BY id
                        FOR UPDATE
                        """,
                        list(demand_by_product),
                    )
                    product_by_id = {product["id"]: product for product in locked_products}
                    levels = await lock_levels(conn, branch_id, list(demand_by_product))
                    for product_id, demanded_quantity in demand_by_product.items():
                        product = product_by_id.get(product_id)
                        if not product or not product["is_active"]:
                            raise ValueError(f"Product {product_id} is missing or inactive")
                        if levels[product_id] < demanded_quantity:
                            raise ValueError(f"Insufficient stock for product {product_id}")
                    for item in order.items:
                        check_qty(product_by_id[item.product_id]["unit"], item.quantity)
                    # The goods are sold, so a price or discount that is too generous only marks the sale.
                    below_list = False
                    for item in order.items:
                        price, list_price = item.unit_price, product_by_id[item.product_id]["sell_price"]
                        if item.pack_id:
                            pack = await conn.fetchrow(
                                "SELECT factor, sell_price FROM tenant_data.product_packs "
                                "WHERE id = $1 AND product_id = $2",
                                item.pack_id, item.product_id,
                            )
                            if not pack:
                                raise ValueError(f"{item.product_name} has no such pack")
                            price = item.pack_price
                            if pack["sell_price"] is not None:
                                list_price = pack["sell_price"]
                            elif list_price is not None:
                                list_price *= pack["factor"]
                        if price is not None and list_price is not None and price < round(list_price, 2):
                            below_list = True
                    flags = ["price_below_list"] if below_list else []
                    role = sellers.get(order.sold_by) or auth.get("role")
                    limit = Decimal("5") if discount_limit is None else discount_limit
                    if role not in MANAGER_ROLES and order.discount > round(order.subtotal * limit / 100, 2):
                        flags.append("discount_above_limit")

                    stored = order.stored_lines()
                    # What is stored is always "before VAT" plus VAT, so an inclusive order is turned into that.
                    subtotal, discount, tax = order.subtotal, order.discount, order.tax_amount
                    if order.prices_include_vat:
                        subtotal = sum((net for net, _ in stored), Decimal("0"))
                        discount = sum((share for _, share in stored), Decimal("0"))
                        tax = sum((item.vat_amount for item in order.items), Decimal("0"))

                    invoice_id = await conn.fetchval(
                        """
                        INSERT INTO tenant_data.invoices (
                            tenant_id, branch_id, invoice_no, source_order_id, total_amount, subtotal, discount,
                            total_vat, buyer_name_en, phone, status, amount_paid, balance_due, notes, pos_tender,
                            created_at, created_by, over_credit_limit, rounding, review_flags, shift_id,
                            prices_include_vat
                        ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, 'issued', 0, $5, $11, $12, $13, $14, $15,
                                  $16, $17::jsonb, $18, $19)
                        RETURNING id
                        """,
                        ctx.tenant_id,
                        branch_id,
                        invoice_no,
                        order.order_id,
                        order.total,
                        subtotal,
                        discount,
                        tax,
                        order.customer_name,
                        order.customer_phone,
                        order.notes,
                        order.payment_method,
                        made_at,
                        seller,
                        over_limit,
                        order.rounding,
                        json.dumps(flags) if flags else None,
                        shift_id,
                        order.prices_include_vat,
                    )
                    settlement_id = None
                    if order.collected_amount > 0:
                        settlement_id = await conn.fetchval(
                            """
                            INSERT INTO tenant_data.invoice_settlements (
                                tenant_id, invoice_id, amount, payment_method, source, source_reference, shift_id
                            ) VALUES ($1, $2, $3, $4, 'pos', $5, $6)
                            RETURNING id
                            """,
                            ctx.tenant_id,
                            invoice_id,
                            order.collected_amount,
                            order.payment_method,
                            order.order_id,
                            shift_id,
                        )

                    for item, (line_subtotal, line_discount) in zip(order.items, stored, strict=True):

                        line_id = await conn.fetchval(
                            """
                            INSERT INTO tenant_data.invoice_lines (
                                tenant_id, invoice_id, product_id, description, qty, unit_price,
                                vat_rate_pct, vat_amount, line_total, pack_id, pack_qty, pack_factor, discount_share,
                                warranty_months
                            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13,
                                      COALESCE($14, (SELECT warranty_months FROM tenant_data.products WHERE id = $3)))
                            RETURNING id
                            """,
                            ctx.tenant_id,
                            invoice_id,
                            item.product_id,
                            item.product_name,
                            item.quantity,
                            item.stored_price,
                            item.vat_rate_pct,
                            item.vat_amount,
                            line_subtotal + item.vat_amount,
                            item.pack_id,
                            item.pack_qty,
                            item.pack_factor,
                            # NULL: VAT was on the full value, so returns give it back that way.
                            line_discount if order.vat_after_discount else None,
                            item.warranty_months,
                        )

                        if product_by_id[item.product_id]["has_serials"]:
                            await serials.sell(
                                conn, ctx, branch_id, item.product_id, line_id, item.quantity,
                                serials.clean_till(item.serials, item.quantity), accept_all=True,
                            )
                        await record_movement(
                            conn, ctx, branch_id, item.product_id, "out", item.quantity,
                            "sale", invoice_id, f"POS Sale: {invoice_no}", at=made_at, allow_missing=True,
                        )

                        await conn.execute(
                            """
                            INSERT INTO tenant_data.vat_sales_register_lines (
                                tenant_id, mushak_form, invoice_no, invoice_date,
                                buyer_name_en, description_en, qty, taxable_value, vat_amount,
                                discount_amount, total_amount, hs_code
                            ) VALUES ($1, '6.3', $2, $3, $4, $5, $6, $7, $8, $9, $10,
                                (SELECT hs_code FROM tenant_data.products WHERE id = $11))
                            """,
                            ctx.tenant_id,
                            invoice_no,
                            made_at.date(),
                            order.customer_name,
                            item.product_name,
                            item.quantity,
                            line_subtotal - line_discount if order.vat_after_discount else line_subtotal,
                            item.vat_amount,
                            line_discount,
                            line_subtotal + item.vat_amount - line_discount,
                            item.product_id,
                        )

                    if order.customer_id:
                        sale = {"id": invoice_id, "invoice_no": invoice_no, "phone": order.customer_phone,
                                "buyer_name_en": order.customer_name}
                        await link_customer(conn, sale, order.customer_id)

                    # The VAT of the lines, as in the VAT register: the order's own sum may be 0.01 away.
                    await post_sale(
                        conn, ctx, ref_type="sale", ref_id=invoice_id, total=order.total,
                        vat=sum((item.vat_amount for item in order.items), Decimal("0")),
                        entry_date=made_at.date(), movements="sale", text=f"Sale {invoice_no}",
                        branch_id=branch_id, created_by=seller,
                    )
                    if settlement_id:
                        await post_money(
                            conn, ctx, ref_type="payment", ref_id=settlement_id, method=order.payment_method,
                            amount=order.collected_amount, entry_date=made_at.date(), against=RECEIVABLE,
                            branch_id=branch_id, created_by=seller,
                        )

            except _AlreadySyncedOrder:
                synced_ids.append(order.order_id)
            except ValueError as exc:
                rejected.append({
                    "local_id": order.order_id,
                    "error": [{"loc": ["order"], "msg": str(exc), "type": "value_error"}],
                })
            except Exception:
                logger.exception("Error syncing order %s", order.order_id)
                rejected.append({
                    "local_id": order.order_id,
                    "error": [{
                        "loc": ["order"],
                        "msg": "Order could not be synced; retry later",
                        "type": "runtime_error",
                    }],
                })
            else:
                synced_ids.append(order.order_id)
                server_ids[order.order_id] = str(invoice_id)
                if shift_id:
                    sold_in.add(shift_id)

        for shift_id in sorted(sold_in):
            await mark_late(conn, ctx, shift_id, auth["uid"])

    status = "success" if not rejected and len(synced_ids) == len(orders) else "partial_success" if synced_ids else "failed"
    return {
        "synced_count": len(synced_ids),
        "synced_local_ids": synced_ids,
        # Which invoice each sale became. A phone removes only sales it has this for.
        "server_ids": server_ids,
        # The phone removes nothing while its own clock is far from this.
        "server_time": shop_now().isoformat(),
        "rejected": rejected,
        "status": status,
    }
