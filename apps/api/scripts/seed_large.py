"""Fill the scratch database with one large shop, to time the lists and reports.

Usage (from apps/api): MIGRATE_DATABASE_URL=... python scripts/seed_large.py
It refuses any database but shopper_verify. It writes no books (only services/ledger.py may). It prints the new shop's address and sign-in.
"""

from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path

import asyncpg

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tests.integration.seed import seed_demo  # noqa: E402

PRODUCTS, CUSTOMERS, SUPPLIERS, INVOICES, ORDERS = 20_000, 5_000, 500, 100_000, 5_000

# $1 is the shop, $2 its branch, $3 the number of rows. Rows are numbered so that they can be joined again.
STEPS = [
    (PRODUCTS, """
        INSERT INTO tenant_data.products (tenant_id, sku, name_en, name_bn, unit, buy_price, sell_price, barcode,
                                          stock_quantity)
        SELECT $1, 'SKU' || lpad(n::text, 6, '0'), 'Product ' || md5(n::text), 'পণ্য ' || n, 'pcs', 80, 100,
               '890' || lpad(n::text, 10, '0'), 50
        FROM generate_series(1, $3::int) n"""),
    (None, """
        INSERT INTO tenant_data.stock_levels (tenant_id, branch_id, product_id, quantity)
        SELECT tenant_id, $2, id, stock_quantity FROM tenant_data.products WHERE tenant_id = $1"""),
    (CUSTOMERS, """
        INSERT INTO tenant_data.customers (tenant_id, code, name_en, name_bn, phone)
        SELECT $1, 'C' || lpad(n::text, 6, '0'), 'Customer ' || md5(n::text), 'ক্রেতা ' || n,
               '017' || lpad(n::text, 8, '0')
        FROM generate_series(1, $3::int) n"""),
    (SUPPLIERS, """
        INSERT INTO tenant_data.suppliers (tenant_id, code, name_en, name_bn, phone)
        SELECT $1, 'S' || lpad(n::text, 4, '0'), 'Supplier ' || md5(n::text), 'সরবরাহকারী ' || n,
               '018' || lpad(n::text, 8, '0')
        FROM generate_series(1, $3::int) n"""),
    (INVOICES, """
        WITH c AS (SELECT id, row_number() OVER (ORDER BY code) - 1 AS n FROM tenant_data.customers
                   WHERE tenant_id = $1)
        INSERT INTO tenant_data.invoices (tenant_id, branch_id, customer_id, invoice_no, subtotal, total_vat,
                                          total_amount, amount_paid, balance_due, status, created_at, updated_at)
        SELECT $1, $2, c.id, 'INV' || lpad(g::text, 7, '0'), 200, 0, 200,
               CASE WHEN g % 5 = 0 THEN 0 ELSE 200 END, CASE WHEN g % 5 = 0 THEN 200 ELSE 0 END,
               CASE WHEN g % 5 = 0 THEN 'issued' ELSE 'paid' END,
               now() - ($3::int - g) * interval '5 minutes', now() - ($3::int - g) * interval '5 minutes'
        FROM generate_series(1, $3::int) g JOIN c ON c.n = g % (SELECT count(*) FROM c)"""),
    (None, """
        WITH p AS (SELECT id, row_number() OVER (ORDER BY sku) - 1 AS n FROM tenant_data.products
                   WHERE tenant_id = $1),
        i AS (SELECT id, created_at, row_number() OVER (ORDER BY invoice_no) AS n FROM tenant_data.invoices
              WHERE tenant_id = $1)
        INSERT INTO tenant_data.invoice_lines (tenant_id, invoice_id, product_id, description, qty, unit_price,
                                               vat_rate_pct, vat_amount, line_total, created_at)
        SELECT $1, i.id, p.id, 'Line', 1, 100, 0, 0, 100, i.created_at
        FROM i CROSS JOIN generate_series(0, 1) k JOIN p ON p.n = (i.n * 2 + k) % (SELECT count(*) FROM p)"""),
    (ORDERS, """
        WITH s AS (SELECT id, row_number() OVER (ORDER BY code) - 1 AS n FROM tenant_data.suppliers
                   WHERE tenant_id = $1)
        INSERT INTO tenant_data.purchase_orders (tenant_id, supplier_id, po_no, status, total_amount, balance_due,
                                                 created_at)
        SELECT $1, s.id, 'PO' || lpad(g::text, 6, '0'), 'received', 2400, 2400,
               now() - ($3::int - g) * interval '1 hour'
        FROM generate_series(1, $3::int) g JOIN s ON s.n = g % (SELECT count(*) FROM s)"""),
    (None, """
        WITH p AS (SELECT id, row_number() OVER (ORDER BY sku) - 1 AS n FROM tenant_data.products
                   WHERE tenant_id = $1),
        o AS (SELECT id, row_number() OVER (ORDER BY po_no) AS n FROM tenant_data.purchase_orders
              WHERE tenant_id = $1)
        INSERT INTO tenant_data.po_lines (tenant_id, po_id, product_id, qty, unit_cost, line_total, received_qty)
        SELECT $1, o.id, p.id, 10, 80, 800, 10
        FROM o CROSS JOIN generate_series(0, 2) k JOIN p ON p.n = (o.n * 3 + k) % (SELECT count(*) FROM p)"""),
    (None, """
        INSERT INTO tenant_data.supplier_payments (tenant_id, supplier_id, po_id, payment_no, amount,
                                                   payment_method, created_at)
        SELECT $1, supplier_id, id, 'PAY-' || po_no, 100, 'cash', created_at
        FROM tenant_data.purchase_orders WHERE tenant_id = $1"""),
    (None, """
        INSERT INTO tenant_data.debit_notes (tenant_id, reference_id, po_id, supplier_id, note_no, reason,
            adjustment_amount_taxable, adjustment_amount_vat, total_adjustment, created_at)
        SELECT $1, id, id, supplier_id, 'DN-' || po_no, 'Damaged', 80, 0, 80, created_at
        FROM tenant_data.purchase_orders WHERE tenant_id = $1 AND po_no LIKE '%0'"""),
    (None, """
        INSERT INTO tenant_data.customer_collections (tenant_id, customer_id, amount, payment_method,
                                                      collection_date, created_at)
        SELECT $1, customer_id, 50, 'cash', created_at::date, created_at
        FROM tenant_data.invoices WHERE tenant_id = $1 AND invoice_no LIKE '%0'"""),
]


async def seed(dsn: str) -> dict:
    conn = await asyncpg.connect(dsn, command_timeout=600)
    try:
        if await conn.fetchval("SELECT current_database()") != "shopper_verify":
            raise SystemExit("seed_large.py writes only to the scratch database shopper_verify")
    finally:
        await conn.close()
    shop = await seed_demo(dsn)
    conn = await asyncpg.connect(dsn, command_timeout=600)
    try:
        # No triggers: the audit chain alone would take far longer than the rows.
        await conn.execute("SET session_replication_role = replica")
        for count, sql in STEPS:
            args = [shop["tenant_id"], shop["branch_id"], count]
            # asyncpg wants exactly the parameters that the statement names.
            used = [i for i in (1, 2, 3) if f"${i}" in sql]
            if used == [1, 3]:
                sql, args = sql.replace("$3", "$2"), [args[0], args[2]]
            else:
                args = args[: len(used)]
            await conn.execute(sql, *args)
        await conn.execute("ANALYZE")
    finally:
        await conn.close()
    return shop


if __name__ == "__main__":
    made = asyncio.run(seed(os.environ["MIGRATE_DATABASE_URL"]))
    print(f"shop {made['subdomain']}, user {made['username']}, password {made['password']}")
