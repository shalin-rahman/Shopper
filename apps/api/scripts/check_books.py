"""Check that the books of every shop balance and match the records they stand for. Reads only.

From apps/api, with MIGRATE_DATABASE_URL set: python scripts/check_books.py [--shop <subdomain>] [--line-rounding <taka>]
Exit code: 0 all equal, 1 a difference was found, 2 not everything could be checked.
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path
from uuid import UUID

import asyncpg

if str(API_DIR := Path(__file__).resolve().parents[1]) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from core.config import get_settings  # noqa: E402
from services.ledger import (  # noqa: E402
    ADVANCES, BETWEEN_BRANCHES, INPUT_VAT, INVENTORY, PAYABLE, RECEIVABLE, VAT_PAYABLE, ZERO,
)
from services.migration_service import _target_admin_dsn  # noqa: E402

JOURNALS_SHOWN = 10
# The books keep 4 decimals, so a line is at most half of the last one away from the goods it stands for.
LINE_ROUNDING = Decimal("0.00005")

_UNBALANCED = """
    SELECT journal_id, SUM(GREATEST(net, 0)) AS debit, SUM(GREATEST(-net, 0)) AS credit
    FROM (
        SELECT journal_id, branch_id, SUM(COALESCE(debit, 0) - COALESCE(credit, 0)) AS net,
               MIN(created_at) AS written
        FROM tenant_data.ledger_entries
        WHERE tenant_id = $1 AND journal_id IS NOT NULL
        GROUP BY journal_id, branch_id
    ) branches
    WHERE net <> 0
    GROUP BY journal_id
    ORDER BY MIN(written), journal_id
"""

# An account without a row counts as stored 0: its lines were added to nothing.
_ACCOUNTS = """
    SELECT code, COALESCE(a.current_balance, 0) AS stored, COALESCE(l.net, 0) AS booked
    FROM (SELECT code, current_balance FROM tenant_data.accounts WHERE tenant_id = $1) a
    FULL JOIN (
        SELECT account_code AS code, SUM(COALESCE(debit, 0) - COALESCE(credit, 0)) AS net
        FROM tenant_data.ledger_entries WHERE tenant_id = $1 GROUP BY account_code
    ) l USING (code)
    ORDER BY code
"""

# The records behind the accounts. Migration 051 opened the books from the same sources.
_RECORDS = """
    SELECT
        (SELECT COALESCE(SUM(COALESCE(debit, 0) - COALESCE(credit, 0)), 0) FROM tenant_data.ledger_entries
         WHERE tenant_id = $1 AND (journal_id IS NULL OR reference_type = 'legacy')) AS older,
        (SELECT COALESCE(SUM(total_amount - amount_paid), 0) FROM tenant_data.invoices
         WHERE tenant_id = $1 AND status NOT IN ('draft', 'cancelled'))
        - (SELECT COALESCE(SUM(amount), 0) FROM tenant_data.customer_collections
           WHERE tenant_id = $1 AND voided_at IS NULL)
        + (SELECT COALESCE(SUM(amount), 0) FROM tenant_data.invoice_settlements
           WHERE tenant_id = $1 AND collection_id IS NOT NULL AND status = 'completed') AS receivable,
        (SELECT COALESCE(SUM(amount), 0) FROM tenant_data.supplier_payments
         WHERE tenant_id = $1 AND voided_at IS NULL)
        - (SELECT COALESCE(SUM(COALESCE(received_total, total_amount)), 0) FROM tenant_data.purchase_orders
           WHERE tenant_id = $1 AND status IN ('received', 'partially_received')) AS payable,
        (SELECT COALESCE(SUM(quantity_remaining * unit_cost), 0) FROM tenant_data.cost_layers
         WHERE tenant_id = $1) AS stock,
        (SELECT COALESCE(SUM(quantity), 0) FROM tenant_data.stock_transactions
         WHERE tenant_id = $1 AND transaction_type = 'out') AS moved_out,
        (SELECT COUNT(*) FROM tenant_data.ledger_entries
         WHERE tenant_id = $1 AND account_code = '1200') AS stock_lines,
        -- Money held for a cancelled invoice, or paid online without one.
        (SELECT COALESCE(SUM(r.amount), 0) FROM tenant_data.payment_refunds r
         JOIN tenant_data.payments p ON p.tenant_id = r.tenant_id AND p.id = r.payment_id
         WHERE p.tenant_id = $1 AND p.invoice_id IS NULL AND p.status = 'completed' AND upper(p.currency) = 'BDT')
        - (SELECT COALESCE(SUM(amount_paid), 0) FROM tenant_data.invoices
           WHERE tenant_id = $1 AND status = 'cancelled')
        - (SELECT COALESCE(SUM(amount), 0) FROM tenant_data.payments
           WHERE tenant_id = $1 AND invoice_id IS NULL AND status = 'completed' AND upper(currency) = 'BDT')
        -- Advances on drafts, without the VAT already charged on them.
        - (SELECT COALESCE(SUM(amount - vat_amount), 0) FROM tenant_data.invoice_advances
           WHERE tenant_id = $1 AND status = 'held')
            AS advances,
        -- VAT the shop claims on goods received, less what it gave up on returns.
        (SELECT COALESCE(SUM(l.vat_amount), 0) FROM tenant_data.purchase_receipt_lines l
         JOIN tenant_data.purchase_receipts r ON r.tenant_id = l.tenant_id AND r.id = l.receipt_id
         WHERE l.tenant_id = $1 AND r.vat_claimed)
        - (SELECT COALESCE(SUM(adjustment_amount_vat), 0) FROM tenant_data.debit_notes
           WHERE tenant_id = $1 AND credited IS NOT NULL) AS input_vat,
        -- VAT from before the first journal is in the register only. Empty for a shop without journals.
        (SELECT -COALESCE(SUM(v.vat_amount), 0) FROM tenant_data.vat_sales_register_lines v
         WHERE v.tenant_id = $1 AND v.created_at >= first.at)
        -- VAT kept back from suppliers is owed to the government too.
        - (SELECT COALESCE(SUM(p.amount), 0) FROM tenant_data.supplier_payments p
           WHERE p.tenant_id = $1 AND p.voided_at IS NULL AND p.payment_method = 'vat_deducted'
             AND p.created_at >= first.at) AS vat
    FROM (SELECT MIN(created_at) AS at FROM tenant_data.ledger_entries
          WHERE tenant_id = $1 AND journal_id IS NOT NULL) first
"""


async def check_shop(
    conn: asyncpg.Connection, tenant_id: UUID, line_rounding: Decimal = LINE_ROUNDING
) -> list[str]:
    """One line for each difference: the check, the amount in the books and the amount it should be.

    `line_rounding` is what each line on 1200 may be away from the goods, such as 1.255 kg at 99.99.
    """
    found = []

    def compare(check: str, books: Decimal, should: Decimal, allowed: Decimal = ZERO) -> None:
        if abs(books - should) > allowed:
            found.append(f"{check}: {books:.4f} in the books, should be {should:.4f}")

    journals = await conn.fetch(_UNBALANCED, tenant_id)
    if journals:
        ids = ", ".join(str(row["journal_id"]) for row in journals[:JOURNALS_SHOWN])
        more = f" and {len(journals) - JOURNALS_SHOWN} more" if len(journals) > JOURNALS_SHOWN else ""
        found.append(
            f"journals: {len(journals)} not balanced in total or per branch, "
            f"debits {sum(row['debit'] for row in journals):.4f} too much and "
            f"credits {sum(row['credit'] for row in journals):.4f} too much, should be 0.0000: {ids}{more}"
        )

    booked = {}
    for row in await conn.fetch(_ACCOUNTS, tenant_id):
        booked[row["code"]] = row["booked"]
        if row["stored"] != row["booked"]:
            found.append(
                f"stored balance of {row['code']}: {row['stored']:.4f} is stored, should be {row['booked']:.4f}"
            )

    records = await conn.fetchrow(_RECORDS, tenant_id)
    compare("entries from before the journals", records["older"], ZERO)
    compare(f"{RECEIVABLE} customers owe", booked.get(RECEIVABLE, ZERO), records["receivable"])
    compare(f"{PAYABLE} owed to suppliers", booked.get(PAYABLE, ZERO), records["payable"])
    # A movement's unit cost is kept to 4 decimals too: half of the last one for each unit moved out.
    compare(
        f"{INVENTORY} stock", booked.get(INVENTORY, ZERO), records["stock"],
        Decimal("0.00005") * records["moved_out"] + line_rounding * records["stock_lines"] + Decimal("0.0001"),
    )
    compare(f"{ADVANCES} customer advances", booked.get(ADVANCES, ZERO), records["advances"])
    compare(f"{INPUT_VAT} input VAT", booked.get(INPUT_VAT, ZERO), records["input_vat"])
    if records["vat"] is not None:
        compare(f"{VAT_PAYABLE} VAT", booked.get(VAT_PAYABLE, ZERO), records["vat"])
    compare(f"{BETWEEN_BRANCHES} between branches", booked.get(BETWEEN_BRANCHES, ZERO), ZERO)
    return found


class _Run:
    def __init__(self, only: str | None, line_rounding: Decimal):
        self.only = only
        self.line_rounding = line_rounding
        self.checked = self.differ = 0
        self.failed = False

    def problem(self, where: str, exc: Exception) -> None:
        # Only the server's own words: another error may quote the connection string.
        text = getattr(exc, "message", None) if isinstance(exc, asyncpg.PostgresError) else None
        print(f"{where}: not checked, {text or type(exc).__name__}", file=sys.stderr)
        self.failed = True

    async def shops(self, conn, shops) -> None:
        for shop in shops:
            differences = await check_shop(conn, shop["id"], self.line_rounding)
            self.checked += 1
            self.differ += bool(differences)
            for line in differences:
                print(f"{shop['subdomain']}: {line}")

    async def database(self, dsn: str, where: str, shops=None) -> list:
        """Check these shops in one snapshot, or, without a list, those of the shared database.

        Returns the shops that have their own database, where the shared one may hold old rows of theirs.
        """
        own = []
        try:
            conn = await asyncpg.connect(dsn, timeout=30)
            try:
                async with conn.transaction(isolation="repeatable_read", readonly=True):
                    # A role that row-level security would filter gets an error, not empty tables.
                    await conn.execute("SET LOCAL row_security = off")
                    if shops is None:
                        every = await conn.fetch(
                            "SELECT id, subdomain, dedicated_database_name AS own FROM platform.tenants"
                            " WHERE $1::text IS NULL OR subdomain = $1 ORDER BY subdomain", self.only)
                        if self.only and not every:
                            print(f"There is no shop {self.only}", file=sys.stderr)
                            self.failed = True
                        own = [shop for shop in every if shop["own"]]
                        shops = [shop for shop in every if not shop["own"]]
                    await self.shops(conn, shops)
            finally:
                await conn.close()
        except Exception as exc:
            self.problem(where, exc)
        return own


async def run(only: str | None, line_rounding: Decimal = LINE_ROUNDING) -> int:
    settings = get_settings()
    dsn = (settings.migrate_database_url or "").strip()
    if not dsn:
        print("Set MIGRATE_DATABASE_URL", file=sys.stderr)
        return 2
    checks = _Run(only, line_rounding)
    for shop in await checks.database(settings.normalize_dsn(dsn), "shared database"):
        await checks.database(_target_admin_dsn(shop["own"]), f"{shop['subdomain']} (own database)", [shop])
    if line_rounding != LINE_ROUNDING:
        print(f"Rounding allowed for each line on {INVENTORY}: {line_rounding}, usually {LINE_ROUNDING}")
    print(f"Shops checked: {checks.checked}, with differences: {checks.differ}")
    return 2 if checks.failed else 1 if checks.differ else 0


def _rounding(text: str) -> Decimal:
    try:
        value = Decimal(text)
    except InvalidOperation:
        value = Decimal("NaN")
    if not value.is_finite() or value < 0:
        raise argparse.ArgumentTypeError("give an amount of 0 or more")
    return value


def main() -> int:
    parser = argparse.ArgumentParser(description="Check that the books of every shop balance. Reads only.")
    parser.add_argument("--shop", help="only the shop with this subdomain")
    parser.add_argument(
        "--line-rounding", type=_rounding, default=LINE_ROUNDING, metavar="TAKA",
        help=f"rounding allowed for each line on {INVENTORY}, default %(default)s; more can hide a fault",
    )
    args = parser.parse_args()
    only = args.shop
    try:
        return asyncio.run(run(only.strip().lower() if only is not None else None, args.line_rounding))
    except Exception as exc:
        # Not a traceback: it may quote a setting, and its exit code would say "a difference".
        print(f"Not checked, {type(exc).__name__}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
