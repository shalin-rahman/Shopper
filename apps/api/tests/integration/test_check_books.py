"""scripts/check_books.py finds each kind of fault, and none after a long random run through the API (gate T6)."""

from __future__ import annotations

import os
import random
from collections import Counter
from datetime import timedelta
from decimal import Decimal
from uuid import UUID, uuid4

import pytest
from yarl import URL

from core.clock import shop_today
from scripts.check_books import check_shop
from services.migration_service import TENANT_EXPORT_TABLES
from services.units import line_money, round_bill
from tests.integration.test_invoice_money import COLLECTIONS, INVOICES, _customer
from tests.integration.test_ledger_sales import _issued, gateway  # noqa: F401
from tests.integration.test_opening_balances import _migrate, _old_line, _open, _shop_with_history
from tests.integration.test_own_database import _rows, _script
from tests.integration.test_pos_e2e import live_settings  # noqa: F401
from tests.integration.test_repeated_requests import _branch, _category, _made, _received_po, _supplier
from tests.integration.test_sale_integrity import _product, _return, shop  # noqa: F401

pytestmark = pytest.mark.skipif(
    not (
        os.getenv("INTEGRATION_TEST") == "1"
        and os.getenv("MIGRATE_DATABASE_URL")
        and os.getenv("DATABASE_URL")
    ),
    reason="Set INTEGRATION_TEST=1, MIGRATE_DATABASE_URL and DATABASE_URL to check the books",
)

T = "/v1/tenant"
D = Decimal


# Sound shops.


async def test_a_shop_from_before_the_journals_has_no_difference(shop):  # noqa: F811
    client, db, tenant = shop
    product = await _product(client, "B")
    old = await _issued(client, product)
    await _shop_with_history(client, db, tenant)
    await _old_line(db, tenant, "1100", credit=20)
    assert await check_shop(db, tenant), "before 051 the books do not match the records"
    await _migrate(db)
    assert await check_shop(db, tenant) == []

    # The VAT of the old invoice is only in the register; the VAT of its return is in both.
    await _return(client, old, product, "1")
    await _issued(client, product)
    assert await check_shop(db, tenant) == []


async def test_opening_money_after_sales_with_vat_has_no_difference(shop):  # noqa: F811
    client, db, tenant = shop
    assert await check_shop(db, tenant) == []
    await _issued(client, await _product(client))
    await _open(client, cash="100", bank="50")
    await _issued(client, await _product(client, "B"))
    assert await check_shop(db, tenant) == []


async def test_money_held_as_an_advance_has_no_difference(shop, gateway):  # noqa: F811
    client, db, tenant = shop
    invoice = await _issued(client, await _product(client))
    assert (await client.post(f"{INVOICES}/{invoice}/cancel")).status_code == 200
    for paid_for in (invoice, None):
        payment = await gateway(paid_for, "205")
        assert (await client.post(f"{T}/payments/{payment}/refunds", json={"amount": "5"})).status_code == 201
    assert await db.fetchval(
        "SELECT current_balance FROM tenant_data.accounts WHERE tenant_id = $1 AND code = '2300'", tenant) == -400
    assert await check_shop(db, tenant) == []


async def _thirds(client) -> None:
    """Three receipts of 1.255 kg at 99.99: 125.48745 of goods each, 125.4875 in the books."""
    await _made(client, "/products", {"sku": "R", "name_en": "R", "name_bn": "R", "unit": "kg"})
    for _ in range(3):
        await _made(client, "/inventory/receive", {"sku": "R", "qty": "1.255", "unit_cost": "99.99"})


async def test_rounding_of_weighed_goods_is_no_difference(shop):  # noqa: F811
    client, db, tenant = shop
    await _thirds(client)
    assert await check_shop(db, tenant) == []
    found = ["1200 stock: 376.4625 in the books, should be 376.4624"]
    assert await check_shop(db, tenant, D(0)) == found
    # A real fault is still seen: here the books may be 0.00025 away.
    change = db.transaction()
    await change.start()
    await db.execute("SET LOCAL session_replication_role = replica")
    await db.execute(
        "UPDATE tenant_data.cost_layers SET unit_cost = unit_cost + 0.0002 WHERE tenant_id = $1", tenant)
    assert [line.split(":")[0] for line in await check_shop(db, tenant)] == ["1200 stock"]
    await change.rollback()

    subdomain = await db.fetchval("SELECT subdomain FROM platform.tenants WHERE id = $1", tenant)
    strict, usual, wrong = [
        await _script("--shop", subdomain, *option)
        for option in (["--line-rounding", "0"], [], ["--line-rounding", "-1"])
    ]
    assert (strict.returncode, usual.returncode, wrong.returncode) == (1, 0, 2)
    assert f"{subdomain}: {found[0]}" in strict.stdout and "Rounding allowed" in strict.stdout
    assert "Rounding allowed" not in usual.stdout


# Faults.


_LINE = "id = (SELECT id FROM tenant_data.ledger_entries WHERE tenant_id = $1 AND reference_type = 'sale'"
#: name: (statement, the checks that must find it)
FAULTS = {
    "a changed debit": (
        f"UPDATE tenant_data.ledger_entries SET debit = debit + 1 WHERE {_LINE} AND account_code = '1100' LIMIT 1)",
        {"journals", "stored balance of 1100", "1100 customers owe"}),
    "a journal line at another branch": (
        "UPDATE tenant_data.ledger_entries SET branch_id = (SELECT id FROM tenant_data.branches"
        f" WHERE tenant_id = $1 AND NOT is_main) WHERE {_LINE} AND account_code = '4000' LIMIT 1)",
        {"journals"}),
    "a stored balance": (
        "UPDATE tenant_data.accounts SET current_balance = current_balance + 0.0001"
        " WHERE tenant_id = $1 AND code = '3000'", {"stored balance of 3000"}),
    "a line for an account the shop does not have": (
        f"UPDATE tenant_data.ledger_entries SET account_code = '9999' WHERE {_LINE} AND account_code = '4000' LIMIT 1)",
        {"stored balance of 4000", "stored balance of 9999"}),
    "an old line without its other side": (
        "INSERT INTO tenant_data.ledger_entries (tenant_id, account_code, debit) VALUES ($1, '1001', 3)",
        {"entries from before the journals", "stored balance of 1001"}),
    "a line on 1900 without its other side": (
        f"UPDATE tenant_data.ledger_entries SET account_code = '1900' WHERE {_LINE} AND account_code = '4000' LIMIT 1)",
        {"stored balance of 1900", "stored balance of 4000", "1900 between branches"}),
    "what an invoice was paid": (
        "UPDATE tenant_data.invoices SET amount_paid = amount_paid + 0.0001 WHERE tenant_id = $1 AND status = 'issued'",
        {"1100 customers owe"}),
    "the total of an order": (
        "UPDATE tenant_data.purchase_orders SET total_amount = total_amount - 0.01 WHERE tenant_id = $1",
        {"2100 owed to suppliers"}),
    "a cost layer": (
        "UPDATE tenant_data.cost_layers SET unit_cost = unit_cost + 0.01 WHERE tenant_id = $1", {"1200 stock"}),
    "a register line": (
        "DELETE FROM tenant_data.vat_sales_register_lines WHERE tenant_id = $1 AND vat_amount < 0", {"2200 VAT"}),
    "the VAT of goods received": (
        "WITH r AS (UPDATE tenant_data.purchase_receipts SET vat_claimed = true WHERE tenant_id = $1)"
        " UPDATE tenant_data.purchase_receipt_lines SET vat_amount = vat_amount + 1 WHERE tenant_id = $1",
        {"1300 input VAT"}),
    "money on a cancelled invoice": (
        "UPDATE tenant_data.invoices SET amount_paid = 5 WHERE tenant_id = $1 AND status = 'cancelled'",
        {"2300 customer advances"}),
}


async def _small_shop(client) -> None:
    """One live and one cancelled invoice with VAT, a received order and a second branch."""
    product = await _product(client)
    await _branch(client, "B2")
    await _issued(client, product)
    assert (await client.post(f"{INVOICES}/{await _issued(client, product)}/cancel")).status_code == 200
    await _received_po(client, await _supplier(client), product)


async def test_each_check_finds_its_fault(shop):  # noqa: F811
    client, db, tenant = shop
    await _small_shop(client)
    assert await check_shop(db, tenant) == []
    for name, (statement, checks) in FAULTS.items():
        change = db.transaction()
        await change.start()
        # No triggers: some faults the database would refuse, others it would repair.
        await db.execute("SET LOCAL session_replication_role = replica")
        assert not (await db.execute(statement, tenant)).endswith(" 0"), f"{name}: nothing to change"
        found = await check_shop(db, tenant)
        await change.rollback()
        assert {line.split(":")[0] for line in found} == checks, name
    assert await check_shop(db, tenant) == []


async def test_a_difference_shows_both_amounts_and_the_first_journals(shop):  # noqa: F811
    client, db, tenant = shop
    await _small_shop(client)
    change = db.transaction()
    await change.start()
    await db.execute("SET LOCAL session_replication_role = replica")
    await db.execute("UPDATE tenant_data.invoices SET amount_paid = 5 WHERE tenant_id = $1 AND status = 'issued'", tenant)
    assert await check_shop(db, tenant) == ["1100 customers owe: 204.2500 in the books, should be 199.2500"]
    await db.execute(
        "INSERT INTO tenant_data.ledger_entries (tenant_id, journal_id, account_code, debit, created_at)"
        " SELECT $1, ('00000000-0000-0000-0000-0000000000' || n)::uuid, '1001', 1, now() + n * interval '1 second'"
        " FROM generate_series(10, 21) n", tenant)
    [journals] = [line for line in await check_shop(db, tenant) if line.startswith("journals")]
    await change.rollback()
    assert journals.startswith("journals: 12 not balanced") and "debits 12.0000 too much" in journals
    assert journals.endswith(
        ", ".join(f"00000000-0000-0000-0000-0000000000{n}" for n in range(10, 20)) + " and 2 more")


async def test_the_script_reports_by_exit_code_and_changes_nothing(shop):  # noqa: F811
    client, db, tenant = shop
    await _small_shop(client)
    await client.post(f"{T}/customers", json={"code": "C9", "name_en": "Secret Rahim", "phone": "01712345678"})
    await _made(client, "/suppliers", {"code": "S9", "name_en": "Secret Karim", "phone": "01812345678"})
    subdomain = await db.fetchval("SELECT subdomain FROM platform.tenants WHERE id = $1", tenant)
    before = await _rows(db, TENANT_EXPORT_TABLES, tenant)
    outputs = []

    async def script(*args, **env) -> int:
        done = await _script(*args, **env)
        outputs.append(done.stdout + done.stderr)
        return done.returncode

    assert await script("--shop", subdomain) == 0, outputs
    assert await script("--shop", "no-such-shop") == 2
    # The API's own role sees no rows, so its "all equal" would be false. It is never used by itself either.
    assert await script("--shop", subdomain, MIGRATE_DATABASE_URL=os.environ["DATABASE_URL"]) == 2
    assert await script(MIGRATE_DATABASE_URL="") == 2
    wrong = URL(os.environ["MIGRATE_DATABASE_URL"])
    for bad in (wrong.with_password("wrong-secret"), wrong.with_host("no-such-host"), wrong.with_path("/no_such_db")):
        assert await script(MIGRATE_DATABASE_URL=str(bad)) == 2
    assert await _rows(db, TENANT_EXPORT_TABLES, tenant) == before

    await db.execute(
        "UPDATE tenant_data.invoices SET amount_paid = amount_paid + 1 WHERE tenant_id = $1 AND status = 'issued'",
        tenant)
    before = await _rows(db, TENANT_EXPORT_TABLES, tenant)
    # A suspended shop is checked too, and so is every shop when none is named.
    await db.execute("UPDATE platform.tenants SET status = 'suspended' WHERE id = $1", tenant)
    for args in (["--shop", subdomain.upper()], []):
        assert await script(*args) == 1
        assert f"{subdomain}: 1100 customers owe" in outputs[-1]
    assert await _rows(db, TENANT_EXPORT_TABLES, tenant) == before

    for text in outputs:
        assert text.strip() and "Traceback" not in text
        for private in ("Secret", "01712345678", "01812345678", "wrong-secret", "://", f"{wrong.password}@"):
            assert private not in text, text


# The random run.


SEED = 20261225
EVENTS = 200
METHODS = ("cash", "bank", "bkash", "nagad", "rocket")
# sku: (cost, price, VAT %)
GOODS = {"A": ("33.3333", "89.90", "7.5"), "B": ("12.5", "20", "0"), "C": ("7.7777", "11.35", "15")}
# A and C are weighed, to 3 decimals; B is counted.
UNITS = {"A": "kg", "B": "pcs", "C": "ltr"}
# How many a pack holds: costs that do not divide into whole paisa.
PACKS = {"A": "2.75", "B": "7", "C": "3"}
OWED = "status NOT IN ('draft', 'cancelled')"
# Opening dues of one day have the same time and a random end of their number.
OLDEST = "created_at, left({no}, 9), total_amount"
INVOICE_ORDER, PO_ORDER = OLDEST.format(no="invoice_no"), OLDEST.format(no="po_no")


class _Shop:
    """Does one random event at a time. A method returns False when its event is not possible now.

    Choices follow `random` and the order things were made in, never an id, so a seed repeats its run.
    """

    def __init__(self, client, db, tenant, rng):
        self.client, self.db, self.tenant, self.rng = client, db, tenant, rng
        self.number = 0
        self.line_decimals = self.total_decimals = 2

    async def open(self) -> None:
        main = await self.db.fetchval("SELECT id FROM tenant_data.branches WHERE tenant_id = $1", self.tenant)
        self.branches = [str(main), await _branch(self.client, "B2")]
        self.customers = [await _customer(self.client, f"C{n}") for n in range(3)]
        self.suppliers = [await _supplier(self.client, f"S{n}") for n in range(3)]
        self.category = await _category(self.db, self.tenant)
        self.goods = {}
        for sku, (cost, price, vat) in GOODS.items():
            self.goods[sku] = (await _made(self.client, "/products", {
                "sku": sku, "name_en": sku, "name_bn": sku, "buy_price": cost, "sell_price": price,
                "vat_rate_pct": vat, "unit": UNITS[sku], "stock_quantity": 12}))["id"]
        self.packs = {sku: (await _made(self.client, f"/products/{self.goods[sku]}/packs", {
            "name_en": "pack", "factor": factor}))["id"] for sku, factor in PACKS.items()}

    # Helpers.

    async def send(self, path, body, branch=None) -> dict:
        got = await self.client.post(
            f"{T}{path}", json=body, headers={"X-Shopper-Branch": branch or self.rng.choice(self.branches)})
        assert got.status_code in (200, 201), f"{path} {body}: {got.status_code} {got.text}"
        return got.json()

    def name(self, prefix) -> str:
        self.number += 1
        return f"{prefix}-{self.number}"

    def day(self):
        return shop_today() - timedelta(days=self.rng.randint(0, 5))

    def money(self, most) -> str | None:
        """Up to `most`, now and then all of it. None when that is less than a paisa."""
        paisa = int(D(most) * 100)
        if paisa < 1:
            return None
        return str(D(paisa if self.rng.random() < 0.3 else self.rng.randint(1, paisa)) / 100)

    def part(self, sku, most, least="0") -> D:
        """Some of `most`: whole pieces, or grams. 0 when there is not even one."""
        steps = 1000 if UNITS[sku] != "pcs" else 1
        last = int(D(most) * steps)
        return D(self.rng.randint(min(last, max(1, int(D(least) * steps))), last)) / steps

    async def one_of(self, sql, *args):
        rows = await self.db.fetch(sql, self.tenant, *args)
        return self.rng.choice(rows) if rows else None

    async def basket(self) -> tuple[str, list[tuple[str, D]]] | None:
        """A branch and one or two of the goods it has, with how many."""
        branch = self.rng.choice(self.branches)
        rows = await self.db.fetch(
            "SELECT p.sku, l.quantity FROM tenant_data.stock_levels l JOIN tenant_data.products p ON p.id = l.product_id"
            " WHERE l.tenant_id = $1 AND l.branch_id = $2 AND l.quantity >= 1 ORDER BY p.sku", self.tenant, UUID(branch))
        if not rows:
            return None
        chosen = self.rng.sample(rows, min(len(rows), self.rng.randint(1, 2)))
        return branch, [(row["sku"], self.part(row["sku"], min(D(4), row["quantity"]), "0.1")) for row in chosen]

    def lines(self, items) -> list[tuple[str, D, D]]:
        """The goods with what each line costs in this shop now."""
        return [(sku, qty, line_money(qty, D(GOODS[sku][1]), self.line_decimals)) for sku, qty in items]

    def discount(self, items) -> D:
        if self.rng.random() < 0.5:
            return D(0)
        return D(self.money(sum(amount for *_rest, amount in self.lines(items)) / 4) or 0)

    async def rounding_settings(self) -> bool:
        """The owner changes how the shop rounds. Papers made before keep their amounts."""
        self.line_decimals, self.total_decimals, bought = (self.rng.randint(0, 2) for _ in range(3))
        got = await self.client.patch(f"{T}/settings", json={
            "sale_line_decimals": self.line_decimals, "bill_total_decimals": self.total_decimals,
            "purchase_line_decimals": bought})
        assert got.status_code == 200, got.text
        return True

    async def shift(self) -> bool:
        """Opens the drawer, or counts the open one and finds it some way off."""
        open_one = (await self.client.get(f"{T}/shifts/current")).json()["shift"]
        if not open_one:
            return bool(await self.send("/shifts", {"opening_cash": self.money(500)}))
        counted = max(D(0), D(open_one["expected_cash"]) + self.rng.randint(-500, 500) / D(100))
        return bool(await self.send(f"/shifts/{open_one['id']}/close", {"counted_cash": str(counted)}))

    # Sales.

    async def till(self, paid) -> bool:
        found = await self.basket()
        if not found:
            return False
        branch, items = found
        lines = self.lines(items)
        vats = [line_money(amount, D(GOODS[sku][2]) / 100) for sku, _qty, amount in lines]
        subtotal, discount = sum(amount for *_rest, amount in lines), self.discount(items)
        total, rounding = round_bill(subtotal + sum(vats) - discount, self.total_decimals)
        if total == rounding == 0:
            return False  # Too little to cost anything.
        order = {
            "id": str(uuid4()), "orderNumber": self.name("TILL"), "subtotal": str(subtotal), "discount": str(discount),
            "taxAmount": str(sum(vats)), "total": str(total),
            "lineDecimals": self.line_decimals, "totalDecimals": self.total_decimals, "rounding": str(rounding),
            "amountPaid": str(total) if paid == "all" else (paid == "part" and self.money(total - 1)) or "0",
            "paymentMethod": self.rng.choice(METHODS) if paid else "credit",
            "customerId": self.rng.choice([None, *self.customers]),
            "createdAt": f"{self.day().isoformat()}T00:01:00",
            "items": [{"productId": self.goods[sku], "productName": sku, "quantity": str(qty), "unitPrice": GOODS[sku][1],
                       "vatRatePct": GOODS[sku][2], "vatAmount": str(vat)}
                      for (sku, qty, _amount), vat in zip(lines, vats, strict=True)],
        }
        answer = await self.send("/pos/offline-punch", [order], branch)
        assert answer["synced_count"] == 1 and not answer["rejected"], answer
        return True

    async def till_paid(self):
        return await self.till("all")

    async def till_part_paid(self):
        return await self.till("part")

    async def till_credit(self):
        return await self.till(None)

    async def invoice(self, paid=False) -> bool:
        found = await self.basket()
        if not found:
            return False
        branch, items = found
        made = await self.send("/invoices", {
            "invoice_no": self.name("WEB"), "customer_id": self.rng.choice([None, *self.customers]),
            "discount": str(self.discount(items)),
            "lines": [{"product_id": self.goods[sku], "description": sku, "qty": str(qty),
                       "unit_price": GOODS[sku][1], "vat_rate_pct": GOODS[sku][2]} for sku, qty in items]}, branch)
        amount = self.money(made["total_amount"])
        body = {"payment": {"amount": amount, "payment_method": self.rng.choice(METHODS),
                            "request_id": str(uuid4())}} if paid and amount else {}
        await self.send(f"/invoices/{made['id']}/issue", body, branch)
        return True

    async def invoice_by_pack(self) -> bool:
        branch, sku = self.rng.choice(self.branches), self.rng.choice(list(PACKS))
        held = await self.db.fetchval(
            "SELECT quantity FROM tenant_data.stock_levels WHERE branch_id = $1 AND product_id = $2",
            UUID(branch), UUID(self.goods[sku]))
        if not held or held < D(PACKS[sku]):
            return False
        made = await self.send("/invoices", {
            "invoice_no": self.name("PACK"), "customer_id": self.rng.choice([None, *self.customers]),
            "lines": [{"product_id": self.goods[sku], "description": sku, "pack_id": self.packs[sku], "pack_qty": 1,
                       "pack_price": self.money(200), "vat_rate_pct": GOODS[sku][2]}]}, branch)
        await self.send(f"/invoices/{made['id']}/issue", {}, branch)
        return True

    async def invoice_with_payment(self):
        return await self.invoice(paid=True)

    async def due(self):
        """An invoice something is due on, opening dues too."""
        return await self.one_of(
            f"SELECT * FROM tenant_data.invoices WHERE tenant_id = $1 AND balance_due > 0 AND {OWED}"
            f" ORDER BY {INVOICE_ORDER}")

    async def payment(self):
        due = await self.due()
        return bool(due) and bool(await self.send(f"/invoices/{due['id']}/payments", {
            "amount": self.money(due["balance_due"]), "payment_method": self.rng.choice(METHODS),
            "request_id": str(uuid4())}))

    async def collection(self):
        due = await self.due()
        return bool(due) and bool(await self.send(COLLECTIONS.removeprefix(T), {
            "customer_id": str(due["customer_id"] or self.rng.choice(self.customers)), "invoice_id": str(due["id"]),
            "amount": self.money(due["balance_due"]), "payment_method": self.rng.choice(METHODS),
            "request_id": str(uuid4())}))

    async def sales_return(self):
        line = await self.one_of(
            f"""
            SELECT l.invoice_id, l.product_id, l.description AS sku, l.qty - COALESCE(SUM(r.qty), 0) AS remaining
            FROM tenant_data.invoice_lines l
            JOIN tenant_data.invoices i ON i.id = l.invoice_id
            LEFT JOIN tenant_data.credit_note_lines r ON r.invoice_line_id = l.id
            WHERE l.tenant_id = $1 AND i.{OWED}
            GROUP BY l.id, i.created_at, i.invoice_no
            HAVING l.qty > COALESCE(SUM(r.qty), 0)
            ORDER BY i.created_at, i.invoice_no, l.description
            """)
        if not line:
            return False
        body = {"invoice_id": str(line["invoice_id"]), "reason": "x", "request_id": str(uuid4()),
                "items": [{"product_id": str(line["product_id"]),
                           "qty": str(self.part(line["sku"], line["remaining"]))}]}
        if self.rng.random() < 0.3:
            body["refund"] = {"payment_method": self.rng.choice(METHODS), "request_id": str(uuid4())}
        return bool(await self.send("/invoices/returns", body))

    async def refund(self):
        over = await self.one_of(
            f"SELECT id, ROUND(amount_paid - total_amount, 2) AS amount FROM tenant_data.invoices WHERE tenant_id = $1"
            f" AND {OWED} AND ROUND(amount_paid - total_amount, 2) > 0 ORDER BY {INVOICE_ORDER}")
        return bool(over) and bool(await self.send(f"/invoices/{over['id']}/refunds", {
            "amount": self.money(over["amount"]), "payment_method": self.rng.choice(METHODS),
            "request_id": str(uuid4())}))

    async def cancel(self):
        unpaid = await self.one_of(
            "SELECT id FROM tenant_data.invoices i WHERE tenant_id = $1 AND status = 'issued' AND amount_paid = 0"
            " AND NOT is_opening AND NOT EXISTS (SELECT 1 FROM tenant_data.credit_notes n WHERE n.invoice_id = i.id)"
            f" ORDER BY {INVOICE_ORDER}")
        return bool(unpaid) and bool(await self.send(f"/invoices/{unpaid['id']}/cancel", {}))

    # Purchases.

    async def order_received(self):
        lines = [{"product_id": self.goods[sku], "qty": str(self.part(sku, 9)),
                  "unit_cost": self.rng.choice([GOODS[sku][0], "10.0001", "9.99"])}
                 for sku in self.rng.sample(list(GOODS), self.rng.randint(1, 2))]
        order = await self.send("/procurement/po", {
            "supplier_id": self.rng.choice(self.suppliers), "po_no": self.name("PO"), "lines": lines})
        return bool(await self.send(f"/procurement/po/{order['id']}/receive", {}))

    async def order_by_pack(self):
        sku = self.rng.choice(list(PACKS))
        order = await self.send("/procurement/po", {
            "supplier_id": self.rng.choice(self.suppliers), "po_no": self.name("PO"), "lines": [
                {"product_id": self.goods[sku], "pack_id": self.packs[sku], "pack_qty": self.rng.randint(1, 3),
                 "pack_cost": self.money(200)}]})
        return bool(await self.send(f"/procurement/po/{order['id']}/receive", {}))

    async def order_in_parts(self):
        """Some of one line, with its VAT and other cost. The rest comes later, never, or with order_completed."""
        sku = self.rng.choice(list(GOODS))
        order = await self.send("/procurement/po", {
            "supplier_id": self.rng.choice(self.suppliers), "po_no": self.name("PO"),
            "lines": [{"product_id": self.goods[sku], "qty": "7", "unit_cost": self.rng.choice(["10.0001", "9.99"])}]})
        return bool(await self.send(f"/procurement/po/{order['id']}/receive", {
            "other_cost": self.money(20), "request_id": str(uuid4()), "supplier_invoice_date": str(self.day()),
            "lines": [{"line_id": order["lines"][0]["id"], "qty": str(self.part(sku, 6)),
                       "vat_rate": self.rng.choice(["0", "7.5", "15"])}]}))

    async def _partly_received(self):
        return await self.one_of(
            "SELECT id FROM tenant_data.purchase_orders WHERE tenant_id = $1 AND status = 'partially_received'"
            f" ORDER BY {PO_ORDER}")

    async def order_completed(self):
        order = await self._partly_received()
        return bool(order) and bool(await self.send(f"/procurement/po/{order['id']}/receive", {}))

    async def order_closed(self):
        order = await self._partly_received()
        return bool(order) and bool(await self.send(f"/procurement/po/{order['id']}/close", {}))

    async def vat_registered(self):
        got = await self.client.patch(f"{T}/settings", json={"vat_registered": self.rng.random() < 0.7})
        assert got.status_code == 200, got.text
        return True

    async def advance(self) -> bool:
        draft = await self.one_of(
            "SELECT i.id, i.total_amount - COALESCE((SELECT SUM(a.amount) FROM tenant_data.invoice_advances a"
            " WHERE a.invoice_id = i.id AND a.status = 'held'), 0) AS open FROM tenant_data.invoices i"
            " WHERE i.tenant_id = $1 AND i.status = 'draft' ORDER BY i.invoice_no")
        if not draft or not await self.db.fetchval(
                "SELECT vat_registered FROM platform.tenant_settings WHERE tenant_id = $1", self.tenant):
            basket = await self.basket()
            if not basket:
                return False
            branch, items = basket
            await self.client.patch(f"{T}/settings", json={"vat_registered": True})
            made = await self.send("/invoices", {
                "invoice_no": self.name("D"),
                "lines": [{"product_id": self.goods[sku], "description": sku, "qty": str(qty), "unit_price": GOODS[sku][1],
                           "vat_rate_pct": GOODS[sku][2]} for sku, qty in items]}, branch)
            draft = {"id": made["id"], "open": made["total_amount"]}
        amount = self.money(draft["open"])
        if not amount:
            return False
        await self.send(f"/invoices/{draft['id']}/advances", {
            "amount": amount, "payment_method": self.rng.choice(METHODS), "request_id": str(uuid4())})
        return True

    async def _held(self):
        return await self.one_of(
            "SELECT a.id, a.invoice_id, a.branch_id, a.amount FROM tenant_data.invoice_advances a"
            " WHERE a.tenant_id = $1 AND a.status = 'held' ORDER BY a.advance_no")

    async def advance_issued(self) -> bool:
        held = await self._held()
        if not held:
            return False
        got = await self.client.post(
            f"{T}/invoices/{held['invoice_id']}/issue", json={}, headers={"X-Shopper-Branch": str(held["branch_id"])})
        assert got.status_code in (200, 409), got.text  # 409: the goods have sold out
        return got.status_code == 200

    async def advance_returned(self) -> bool:
        held = await self._held()
        if not held:
            return False
        await self.send(f"/invoices/{held['invoice_id']}/advances/{held['id']}/return", {
            "payment_method": self.rng.choice(METHODS), "request_id": str(uuid4())}, str(held["branch_id"]))
        return True

    async def pay_supplier(self, supplier, amount, **extra) -> bool:
        return bool(await self.send("/procurement/payments", {
            "supplier_id": str(supplier), "payment_no": self.name("SP"), "amount": amount,
            "payment_method": self.rng.choice(METHODS), "request_id": str(uuid4()), **extra}))

    async def supplier_payment(self):
        order = await self.one_of(
            "SELECT * FROM tenant_data.purchase_orders WHERE tenant_id = $1"
            " AND status IN ('received', 'partially_received')"
            f" AND balance_due >= 0.01 ORDER BY {PO_ORDER}")
        return bool(order) and await self.pay_supplier(
            order["supplier_id"], self.money(order["balance_due"]), po_id=str(order["id"]))

    async def vat_deducted(self):
        order = await self.one_of(
            "SELECT * FROM tenant_data.purchase_orders WHERE tenant_id = $1"
            " AND status IN ('received', 'partially_received')"
            f" AND balance_due >= 1 ORDER BY {PO_ORDER}")
        registered = await self.db.fetchval(
            "SELECT vat_registered FROM platform.tenant_settings WHERE tenant_id = $1", self.tenant)
        if not (order and registered):
            return False
        await self.db.execute(
            "UPDATE tenant_data.suppliers SET bin = '0012345678901' WHERE id = $1", order["supplier_id"])
        vat = self.money(order["balance_due"])
        return bool(await self.send("/vat-deductions", {
            "request_id": str(uuid4()), "supplier_id": str(order["supplier_id"]), "po_id": str(order["id"]),
            "lines": [{"invoice_no": self.name("M63"), "invoice_date": "2026-12-31",
                       "value": str(Decimal(str(vat)) * 10), "vat": vat, "deducted": vat}]}))

    async def supplier_advance(self):
        return await self.pay_supplier(self.rng.choice(self.suppliers), self.money(300), is_advance=True)

    async def supplier_return(self):
        branch = self.rng.choice(self.branches)
        line = await self.one_of(
            """
            SELECT o.id, l.product_id, p.sku, LEAST(s.quantity, SUM(l.received_qty) - COALESCE((
                       SELECT SUM(t.quantity) FROM tenant_data.stock_transactions t
                       JOIN tenant_data.debit_notes d ON d.id = t.reference_id
                       WHERE t.reference_type = 'purchase_return' AND d.po_id = o.id
                         AND t.product_id = l.product_id), 0)) AS most
            FROM tenant_data.purchase_orders o
            JOIN tenant_data.po_lines l ON l.po_id = o.id
            JOIN tenant_data.products p ON p.id = l.product_id
            JOIN tenant_data.stock_levels s ON s.product_id = l.product_id AND s.branch_id = $2
            WHERE o.tenant_id = $1 AND o.status IN ('received', 'partially_received')
            GROUP BY o.id, l.product_id, p.sku, s.quantity
            ORDER BY o.created_at, o.po_no, p.sku
            """, UUID(branch))
        if not line or not line["most"]:
            return False
        return bool(await self.send("/suppliers/returns", {
            "po_id": str(line["id"]), "reason": "x", "request_id": str(uuid4()),
            "items": [{"product_id": str(line["product_id"]), "qty": str(self.part(line["sku"], line["most"]))}],
        }, branch))

    # Stock and money.

    async def stock_in(self, **extra) -> bool:
        sku = self.rng.choice(list(GOODS))
        return bool(await self.send("/inventory/receive", {
            "sku": sku, "qty": str(self.part(sku, 6)), "unit_cost": self.rng.choice([GOODS[sku][0], "41.25"]),
            "request_id": str(uuid4()), **extra}))

    async def stock_out(self, path, **extra) -> bool:
        found = await self.basket()
        if not found:
            return False
        branch, [(sku, qty), *_rest] = found
        if path == "transfer":
            [other] = set(self.branches) - {branch}
            extra = {"from_branch_id": branch, "to_branch_id": other}
        return bool(await self.send(
            f"/inventory/{path}", {"sku": sku, "qty": str(qty), "request_id": str(uuid4()), **extra}, branch))

    async def stock_paid_cash(self):
        return await self.stock_in(paid_by="cash")

    async def stock_paid_bank(self):
        return await self.stock_in(paid_by="bank")

    async def stock_paid_wallet(self):
        return await self.stock_in(paid_by="wallet")

    async def stock_from_owner(self):
        return await self.stock_in(paid_by="owner")

    async def stock_on_credit(self):
        return await self.stock_in(paid_by="supplier_credit", supplier_id=self.rng.choice(self.suppliers))

    async def gift_in(self):
        return await self.stock_in(type="gift_in")

    async def gift_out(self):
        return await self.stock_out("adjust", type="gift_out")

    async def damage(self):
        return await self.stock_out("adjust", type="damage")

    async def stock_count(self):
        found = await self.basket()
        if not found:
            return False
        branch, [(sku, qty), *_rest] = found
        count = await self.send("/inventory/counts", {}, branch)
        line = next(row for row in count["lines"] if row["sku"] == sku)
        # Some short, or one over.
        counted = D(str(line["snapshot_qty"])) + self.rng.choice([-qty, D(1)])
        saved = await self.client.put(
            f"{T}/inventory/counts/{count['id']}/lines", headers={"X-Shopper-Branch": branch},
            json={"lines": [{"product_id": line["product_id"], "counted_qty": str(counted)}]})
        assert saved.status_code == 200, saved.text
        return bool(await self.send(f"/inventory/counts/{count['id']}/approve", {}, branch))

    async def branch_transfer(self):
        return await self.stock_out("transfer")

    async def expense(self):
        return bool(await self.send("/expenses", {
            "category_id": self.category, "amount": self.money(500), "payment_method": self.rng.choice(METHODS),
            "expense_date": self.day().isoformat(), "request_id": str(uuid4())}))

    async def account_transfer(self):
        source, target = self.rng.sample(["1000", "1001", "1002", "1003", "3000"], 2)
        return bool(await self.send("/accounts/transfer", {
            "from_account_code": source, "to_account_code": target, "amount": self.money(1000),
            "request_id": str(uuid4())}))

    # Opening dues.

    async def opening_due(self, kind, papers, party, corrected) -> bool:
        """The first opening due of a customer or supplier, or another amount for one that is there."""
        everyone = self.customers if kind == "customers" else self.suppliers
        rows = {str(row[party]): row for row in await self.db.fetch(
            f"SELECT * FROM tenant_data.{papers} WHERE tenant_id = $1 AND is_opening", self.tenant)}
        choices = [who for who in everyone if (who in rows) == corrected]
        if not choices:
            return False
        who = self.rng.choice(choices)
        before, paid = (rows[who]["total_amount"], rows[who]["amount_paid"]) if corrected else (D(0), D(0))
        return bool(await self.send(f"/{kind}/{who}/opening-due", {
            "amount": str(paid + D(self.money(400))), "previous": str(before), "as_of": self.day().isoformat(),
            "request_id": str(uuid4())}))

    async def customer_opening(self):
        return await self.opening_due("customers", "invoices", "customer_id", False)

    async def customer_opening_corrected(self):
        return await self.opening_due("customers", "invoices", "customer_id", True)

    async def supplier_opening(self):
        return await self.opening_due("suppliers", "purchase_orders", "supplier_id", False)

    async def supplier_opening_corrected(self):
        return await self.opening_due("suppliers", "purchase_orders", "supplier_id", True)


KINDS = [
    "till_paid", "till_part_paid", "till_credit", "invoice", "invoice_with_payment", "payment", "collection",
    "invoice_by_pack", "order_by_pack", "order_in_parts", "order_completed", "order_closed", "vat_registered",
    "sales_return", "refund", "cancel", "order_received", "supplier_payment", "vat_deducted", "supplier_advance",
    "supplier_return",
    "stock_paid_cash", "stock_paid_bank", "stock_paid_wallet", "stock_from_owner", "stock_on_credit", "gift_in",
    "gift_out", "damage", "branch_transfer", "expense", "account_transfer", "customer_opening",
    "customer_opening_corrected", "supplier_opening", "supplier_opening_corrected", "rounding_settings", "shift", "stock_count",
    "advance", "advance_issued", "advance_returned",
]


async def test_the_books_match_after_200_random_events(shop):  # noqa: F811
    client, db, tenant = shop
    rng = random.Random(SEED)
    place = _Shop(client, db, tenant, rng)
    await place.open()
    assert await check_shop(db, tenant) == []

    done: list[str] = []
    tried = 0
    kind = None
    try:
        while len(done) < EVENTS:
            tried += 1
            assert tried < 10 * EVENTS, "hardly any event is possible"
            # A kind that has not happened yet is four times as likely.
            kind = rng.choice(KINDS + 3 * [other for other in KINDS if other not in done])
            if not await getattr(place, kind)():
                continue
            done.append(kind)
            if len(done) % 25 == 0:
                assert await check_shop(db, tenant) == []
    except Exception as exc:
        raise AssertionError(
            f"seed {SEED}, event {len(done)} done, last tried {kind}, before it {done[-10:]}: {exc}") from exc

    counts = Counter(done)
    assert sum(counts.values()) == EVENTS and set(counts) == set(KINDS), counts
