"""Mushak 6.2.1: the purchase and sale book, one running account for each product.

Built from the stock movements, so it always agrees with the stock. A return is a minus purchase or sale.
Closing values are what the remaining goods cost, not the form's "column 8 less column 16", which would mix
selling prices into stock and can go below zero.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from services.stock import _signed

_ZERO = Decimal("0")

# One row for what one paper did to one product.
_MOVES_SQL = """
    SELECT product_id, reference_type, reference_id, reason_code, transaction_type, created_at,
           SUM(quantity) AS qty, SUM(quantity * COALESCE(unit_cost, 0)) AS cost
    FROM tenant_data.stock_transactions
    WHERE voided_at IS NULL AND reference_type IS DISTINCT FROM 'transfer'
      AND created_at >= $1::date AND created_at < $2::date + 1
    GROUP BY product_id, reference_type, reference_id, reason_code, transaction_type, created_at
    ORDER BY created_at
"""

_OPENING_SQL = """
    SELECT product_id, transaction_type, SUM(quantity) AS qty, SUM(quantity * COALESCE(unit_cost, 0)) AS cost
    FROM tenant_data.stock_transactions
    WHERE voided_at IS NULL AND reference_type IS DISTINCT FROM 'transfer' AND created_at < $1::date
    GROUP BY product_id, transaction_type
"""


async def _papers(conn, moves) -> dict:
    """Who and which paper stands behind each movement, keyed by (reference_type, reference_id, product_id)."""
    def ids(*types):
        return list({m["reference_id"] for m in moves if m["reference_type"] in types and m["reference_id"]})

    found = {}
    # Sales, and cancelled ones: the invoice's own lines.
    for row in await conn.fetch(
        """
        SELECT i.id, l.product_id, i.invoice_no, i.created_at::date AS day,
               COALESCE(i.buyer_name_en, i.buyer_name_bn) AS name,
               COALESCE(i.buyer_address_en, i.buyer_address_bn) AS address,
               COALESCE(i.buyer_bin, i.buyer_nid) AS number, SUM(l.qty) AS qty,
               SUM(l.line_total - l.vat_amount - COALESCE(l.discount_share, 0)) AS value, SUM(l.vat_amount) AS vat
        FROM tenant_data.invoices i JOIN tenant_data.invoice_lines l ON l.invoice_id = i.id
        WHERE i.id = ANY($1::uuid[]) GROUP BY i.id, l.product_id
        """,
        ids("sale", "sale_cancel"),
    ):
        for kind in ("sale", "sale_cancel"):
            found[(kind, row["id"], row["product_id"])] = dict(row)
    # Sales returns: the credit note's lines, with the buyer of its invoice.
    for row in await conn.fetch(
        """
        SELECT n.id, l.product_id, i.invoice_no, i.created_at::date AS day,
               COALESCE(i.buyer_name_en, i.buyer_name_bn) AS name,
               COALESCE(i.buyer_address_en, i.buyer_address_bn) AS address,
               COALESCE(i.buyer_bin, i.buyer_nid) AS number, SUM(l.qty) AS qty,
               SUM(l.taxable_amount) AS value, SUM(l.vat_amount) AS vat
        FROM tenant_data.credit_notes n
        JOIN tenant_data.credit_note_lines l ON l.credit_note_id = n.id
        JOIN tenant_data.invoices i ON i.id = n.invoice_id
        WHERE n.id = ANY($1::uuid[]) GROUP BY n.id, i.id, l.product_id
        """,
        ids("return"),
    ):
        found[("return", row["id"], row["product_id"])] = dict(row)
    # Purchases against an order. A receipt and its stock rows are written in one transaction.
    for row in await conn.fetch(
        """
        SELECT o.id, l.product_id, r.created_at, COALESCE(r.supplier_invoice_no, o.po_no) AS invoice_no,
               r.supplier_invoice_date AS day, SUM(l.qty) AS qty, SUM(l.goods_value) AS value
        FROM tenant_data.purchase_receipts r
        JOIN tenant_data.purchase_receipt_lines l ON l.receipt_id = r.id
        JOIN tenant_data.purchase_orders o ON o.id = r.po_id
        WHERE o.id = ANY($1::uuid[]) GROUP BY o.id, r.id, l.product_id
        """,
        ids("po"),
    ):
        found[("po", row["id"], row["product_id"], row["created_at"])] = dict(row)
    sellers = """
        SELECT {id} AS id, {no} AS invoice_no, s.name_en AS name, s.address, s.bin AS number
        FROM tenant_data.{table} x JOIN tenant_data.suppliers s ON s.id = x.supplier_id
        WHERE x.id = ANY($1::uuid[])
    """
    for kind, table, no in (("po", "purchase_orders", "x.po_no"), ("purchase_return", "debit_notes", "x.note_no")):
        for row in await conn.fetch(sellers.format(id="x.id", no=no, table=table), ids(kind)):
            found[(kind, row["id"])] = dict(row)
    return found


def _remarks(move) -> str | None:
    kind, reason = move["reference_type"], move["reason_code"]
    if kind == "purchase_return":
        return "Purchase return"
    if kind == "return":
        return "Sales return"
    if kind == "sale_cancel":
        return "Cancelled sale"
    if kind == "stock_count":
        return "Stock count"
    if kind in ("sale", "po") or reason == "purchase":
        return None
    return {"opening": "Opening stock", "adjustment": "Adjustment"}.get(reason, reason)


def _line(move, qty, cost, papers) -> dict:
    """The purchase or the sale side of one movement. Neither for a count, a loss or a correction."""
    kind, ref, product = move["reference_type"], move["reference_id"], move["product_id"]
    if kind in ("sale", "sale_cancel", "return"):
        paper = papers.get((kind, ref, product))
        if not paper:
            return {}
        sold = -qty
        part = sold / paper["qty"]
        return {
            "goods": True, "sold_qty": sold, "taxable_value": _money(paper["value"] * part),
            "vat_amount": _money(paper["vat"] * part), "buyer_name": paper["name"],
            "buyer_address": paper["address"], "buyer_number": paper["number"],
            "sales_invoice_no": paper["invoice_no"], "sales_invoice_date": paper["day"],
        }
    if kind not in ("po", "purchase_return") and move["reason_code"] != "purchase":
        return {}
    seller = papers.get((kind, ref)) or {}
    receipt = papers.get((kind, ref, product, move["created_at"]))
    value = _money(receipt["value"] * qty / receipt["qty"]) if receipt else _money(cost)
    paper = receipt or seller
    return {
        "purchase_qty": qty, "purchase_value": value, "seller_name": seller.get("name"),
        "seller_address": seller.get("address"), "seller_number": seller.get("number"),
        "purchase_invoice_no": paper.get("invoice_no"),
        "purchase_invoice_date": receipt["day"] if receipt else (move["created_at"].date() if seller else None),
    }


def _money(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"))


async def book_lines(conn, start: date, end: date) -> list[dict]:
    """Every product that had stock or a movement, its rows in order of time."""
    moves = await conn.fetch(_MOVES_SQL, start, end)
    held: dict = {}
    for row in await conn.fetch(_OPENING_SQL, start):
        qty, cost = held.get(row["product_id"], (_ZERO, _ZERO))
        held[row["product_id"]] = (
            qty + _signed(row["transaction_type"], row["qty"]), cost + _signed(row["transaction_type"], row["cost"]))
    wanted = {m["product_id"] for m in moves} | {p for p, (qty, cost) in held.items() if qty or cost}
    products = await conn.fetch(
        "SELECT id, name_en, unit FROM tenant_data.products WHERE id = ANY($1::uuid[]) ORDER BY name_en, id",
        list(wanted),
    )
    papers = await _papers(conn, moves)
    by_product: dict = {}
    for move in moves:
        by_product.setdefault(move["product_id"], []).append(move)

    lines = []
    for product in products:
        qty, value = held.get(product["id"], (_ZERO, _ZERO))
        head = {"product_name": product["name_en"], "unit": product["unit"]}
        for move in by_product.get(product["id"]) or [None]:
            line = dict(head, opening_qty=qty, opening_value=_money(value))
            if move is None:
                line.update(date=start, total_qty=qty, total_value=_money(value))
            else:
                change = _signed(move["transaction_type"], move["qty"])
                cost = _signed(move["transaction_type"], move["cost"])
                side = _line(move, change, cost, papers)
                line.update(side, date=move["created_at"].date(), remarks=_remarks(move))
                line["total_qty"] = qty + line.get("purchase_qty", _ZERO)
                line["total_value"] = _money(value + line.get("purchase_value", _ZERO))
                if line.pop("goods", False):
                    line["description"] = product["name_en"]
                qty, value = qty + change, value + cost
            lines.append(dict(line, closing_qty=qty, closing_value=_money(value)))
    return lines
