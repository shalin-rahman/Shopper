"""Who bought, as printed on an invoice, and the 200,000 taka rule of Mushak 6.10."""

from __future__ import annotations

from decimal import Decimal
from typing import Any
from uuid import UUID

from fastapi import HTTPException

from core.tax_numbers import HIGH_VALUE

# The same test as InvoiceOut.buyer_number_missing, for a query on tenant_data.invoices.
NUMBER_MISSING_SQL = f"""(total_amount >= {HIGH_VALUE} AND status NOT IN ('draft', 'cancelled') AND NOT is_opening
    AND COALESCE(buyer_bin, buyer_nid, buyer_tin) IS NULL)"""

FIELDS = (
    "buyer_name_en", "buyer_name_bn", "phone", "buyer_address_en", "buyer_address_bn",
    "buyer_bin", "buyer_nid", "buyer_tin",
)


def buyer_number(row: Any) -> str | None:
    """The number for a register that has room for one. The BIN comes first."""
    row = dict(row)
    return row.get("buyer_bin") or row.get("buyer_nid") or row.get("buyer_tin") or None


def require_number(total: Decimal, buyer: Any | None) -> None:
    """buyer: the customer's details, or None when the invoice has no customer."""
    if total < HIGH_VALUE:
        return
    if buyer is None:
        raise HTTPException(
            status_code=400,
            detail="Customer ID is required for high-value invoices (>= 200,000 BDT) for Mushak 6.10 compliance.",
        )
    if not buyer_number(buyer):
        raise HTTPException(
            status_code=400,
            detail="Customer must have a valid TIN, NID, or BIN for high-value invoices per Mushak 6.10 requirements.",
        )


def over(kept: Any, customer: dict | None) -> dict | None:
    """The customer's details over what the invoice already holds: an empty one erases nothing."""
    buyer = {key: kept[key] for key in FIELDS if kept and kept.get(key)}
    # The three numbers belong to one person, and the name goes with them.
    if buyer_number(customer or {}):
        for key in ("buyer_bin", "buyer_nid", "buyer_tin"):
            buyer.pop(key, None)
    elif buyer_number(buyer):
        customer = {
            key: value for key, value in (customer or {}).items()
            if not (key.startswith("buyer_name") and buyer.get(key))
        }
    buyer.update({key: value for key, value in (customer or {}).items() if value})
    return buyer if buyer or customer else None


async def customer_as_buyer(conn, customer_id: UUID | None) -> dict | None:
    if not customer_id:
        return None
    row = await conn.fetchrow(
        """
        SELECT name_en AS buyer_name_en, name_bn AS buyer_name_bn, phone,
               billing_address_en AS buyer_address_en, billing_address_bn AS buyer_address_bn,
               NULLIF(bin, '') AS buyer_bin, NULLIF(nid, '') AS buyer_nid, NULLIF(tin, '') AS buyer_tin
        FROM tenant_data.customers WHERE id = $1
        """,
        customer_id,
    )
    return dict(row) if row else None


async def buyer_on_paper(conn, invoice: Any) -> dict:
    """What a printed invoice says about the buyer: the stored details, or for a draft the customer's."""
    invoice = dict(invoice)
    stored = {key: invoice.get(key) for key in FIELDS}
    if invoice.get("status") == "draft":
        return await customer_as_buyer(conn, invoice.get("customer_id")) or stored
    return stored


def number_line(buyer: dict, bn: bool = False) -> str:
    """The buyer's number with its name, e.g. "BIN: 0001234560101", or nothing."""
    for key, en, label_bn in (("buyer_bin", "BIN", "বিআইএন"), ("buyer_nid", "NID", "এনআইডি"), ("buyer_tin", "TIN", "টিআইএন")):
        if buyer.get(key):
            return f"{label_bn if bn else en}: {buyer[key]}"
    return ""


def refuse_opening(invoice: Any) -> None:
    """An opening due is money owed, not a sale: it has no tax invoice and cannot be cancelled."""
    if dict(invoice).get("is_opening"):
        raise HTTPException(status_code=409, detail="This is an opening due, not a sale")


async def store_buyer(conn, invoice: Any, buyer: dict) -> dict:
    """Write the buyer on the invoice. Returns the invoice with the new values.

    The caller holds the invoice lock.
    """
    values = [buyer.get(key) for key in FIELDS]
    sets = ", ".join(f"{key} = ${n}" for n, key in enumerate(FIELDS, start=2))
    await conn.execute(
        f"UPDATE tenant_data.invoices SET {sets}, updated_at = now() WHERE id = $1", invoice["id"], *values
    )
    return {**dict(invoice), **dict(zip(FIELDS, values, strict=True))}


async def store_late_buyer(conn, invoice: Any, buyer: dict) -> None:
    """The same for a sale already in the VAT register: its own lines (6.3) and its credit notes (6.7)."""
    await store_buyer(conn, invoice, buyer)
    await conn.execute(
        """
        UPDATE tenant_data.vat_sales_register_lines
        SET buyer_name_en = $2, buyer_name_bn = $3, tin = $4
        WHERE (mushak_form = '6.3' AND invoice_no = $1)
           OR (mushak_form = '6.7' AND invoice_no IN (
                SELECT note_no FROM tenant_data.credit_notes WHERE invoice_id = $5))
        """,
        invoice["invoice_no"], buyer.get("buyer_name_en"), buyer.get("buyer_name_bn"), buyer_number(buyer),
        invoice["id"],
    )


async def link_customer(conn, invoice: Any, customer_id: UUID) -> None:
    """A till sale becomes this customer's. The caller holds the invoice lock.

    With a number on the customer and none on the sale, the name comes along with the number, so
    the two on the paper belong together. Otherwise the customer only fills what is empty.
    """
    await conn.execute(
        "UPDATE tenant_data.invoices SET customer_id = $2, updated_at = now() WHERE id = $1",
        invoice["id"], customer_id,
    )
    customer = await customer_as_buyer(conn, customer_id) or {}
    stored = {key: dict(invoice).get(key) for key in FIELDS}
    first, second = (customer, stored) if buyer_number(customer) and not buyer_number(stored) else (stored, customer)
    buyer = {key: first.get(key) or second.get(key) for key in FIELDS}
    if buyer_number(stored):
        # Never mix the numbers of two people.
        buyer |= {key: stored[key] for key in ("buyer_bin", "buyer_nid", "buyer_tin")}
    await store_late_buyer(conn, invoice, buyer)
