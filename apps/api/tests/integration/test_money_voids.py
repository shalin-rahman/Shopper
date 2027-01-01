"""Cancel or edit a saved entry, manage categories and change one's own password (D19 to D21, U13)."""
import asyncio
import json
import os
from datetime import date
from decimal import Decimal
from uuid import uuid4

import pytest

from scripts.check_books import check_shop
from tests.integration.seed import drop_tenant, seed_demo
from tests.integration.test_invoice_money import INVOICES, _customer, _get, _invoice, _pay, _state
from tests.integration.test_pos_e2e import _migrate_dsn, live_settings  # noqa: F401
from tests.integration.test_repeated_requests import T, _category, _made, _received_po, _supplier
from tests.integration.test_sale_integrity import _product, shop  # noqa: F401
from tests.integration.test_staff_access import PASSWORD, _login, _staff

pytestmark = pytest.mark.skipif(
    not (os.getenv("INTEGRATION_TEST") == "1"), reason="INTEGRATION_TEST=1 and a scratch database are needed",
)

KINDS = ("expense", "collection", "payment", "supplier_payment", "transfer")
# Where each kind is voided and edited, and its table. A transfer is only edited.
PATHS = {
    "expense": (f"{T}/expenses", "expenses"),
    "collection": (f"{T}/customers/collections", "customer_collections"),
    "payment": (f"{INVOICES}/payments", "invoice_settlements"),
    "supplier_payment": (f"{T}/procurement/payments", "supplier_payments"),
    "transfer": (f"{T}/accounts/transfers", "account_transfers"),
}


async def _money(shop, kind) -> str:  # noqa: F811
    """One saved entry of 100 of the kind; its id."""
    client, db, tenant_id = shop
    if kind == "expense":
        return (await _made(client, "/expenses", {
            "category_id": await db.fetchval(
                "SELECT id::text FROM tenant_data.expense_categories WHERE tenant_id = $1 AND name_en = 'Rent'",
                tenant_id) or await _category(db, tenant_id), "amount": "100", "request_id": str(uuid4())}))["id"]
    if kind == "collection":
        customer = await _customer(client, f"C-{uuid4().hex[:6]}")
        invoice = await _invoice(client, await _product(client, f"P-{uuid4().hex[:6]}"), customer=customer)
        return (await _made(client, "/customers/collections", {
            "customer_id": customer, "invoice_id": invoice["id"], "amount": "100", "payment_method": "cash",
            "request_id": str(uuid4())}))["id"]
    if kind == "payment":
        invoice = await _invoice(client, await _product(client, f"P-{uuid4().hex[:6]}"), qty="2")
        assert (await _pay(client, invoice["id"], "100")).status_code == 201
        return str(await db.fetchval(
            "SELECT id FROM tenant_data.invoice_settlements WHERE invoice_id = $1::uuid", invoice["id"]))
    if kind == "supplier_payment":
        supplier = await _supplier(client, f"S-{uuid4().hex[:6]}")
        po = await _received_po(client, supplier, await _product(client, f"P-{uuid4().hex[:6]}"))
        return (await _made(client, "/procurement/payments", {
            "supplier_id": supplier, "po_id": po, "payment_no": f"SP-{uuid4().hex[:6]}", "amount": "100",
            "payment_method": "cash", "request_id": str(uuid4())}))["id"]
    await db.execute("SELECT tenant_data.provision_system_accounts($1)", tenant_id)
    made = await _made(client, "/accounts/transfer", {
        "from_account_code": "1000", "to_account_code": "1001", "amount": "100", "request_id": str(uuid4())})
    return made["transfer_id"]


async def _void(client, kind, entry, request_id=None, reason="Typed wrong", **kwargs):
    return await client.post(f"{PATHS[kind][0]}/{entry}/void",
                             json={"reason": reason, "request_id": request_id or str(uuid4())}, **kwargs)


async def _edit(client, kind, entry, request_id=None, amount="80", **kwargs):
    return await client.patch(f"{PATHS[kind][0]}/{entry}", json={
        "amount": amount, "reason": "Typed wrong", "request_id": request_id or str(uuid4())}, **kwargs)


async def _row(db, kind, entry):
    return await db.fetchrow(f"SELECT * FROM tenant_data.{PATHS[kind][1]} WHERE id = $1::uuid", str(entry))


async def _net(db, ref_id) -> Decimal:
    """What the journals of one entry still move: 0 once it is reversed."""
    rows = await db.fetch(
        "SELECT account_code, sum(debit - credit) AS net FROM tenant_data.ledger_entries"
        " WHERE reference_id = $1::uuid GROUP BY account_code", str(ref_id))
    return sum((abs(r["net"]) for r in rows), Decimal(0))


async def _backdate(db, ref_id) -> date:
    """Move one entry's journal into an earlier period; returns its date."""
    await db.execute(
        "UPDATE tenant_data.ledger_entries SET entry_date = entry_date - 40 WHERE reference_id = $1::uuid", str(ref_id))
    return await db.fetchval(
        "SELECT min(entry_date) FROM tenant_data.ledger_entries WHERE reference_id = $1::uuid", str(ref_id))


async def _dates(db, ref_id) -> set[date]:
    rows = await db.fetch(
        "SELECT DISTINCT entry_date FROM tenant_data.ledger_entries WHERE reference_id = $1::uuid", str(ref_id))
    return {r["entry_date"] for r in rows}


async def _edit_log(db, table, new_id):
    """The one change-log row an edit writes: old values, new values, who and why."""
    rows = await db.fetch(
        "SELECT old_values, new_values, changed_by FROM tenant_data.audit_log"
        " WHERE table_name = $1 AND record_id = $2::uuid AND new_values ? 'edit_reason'",
        f"tenant_data.{table}", str(new_id))
    assert len(rows) == 1 and rows[0]["changed_by"]
    old, new = json.loads(rows[0]["old_values"]), json.loads(rows[0]["new_values"])
    assert new["edit_reason"]
    return old, new


async def _no_difference(db, tenant_id):
    assert await check_shop(db, tenant_id) == []


async def test_each_kind_is_voided_once_and_a_retry_changes_nothing(shop):  # noqa: F811
    client, db, tenant_id = shop
    for kind in KINDS[:4]:
        entry, request = await _money(shop, kind), str(uuid4())
        first = await _void(client, kind, entry, request)
        assert first.status_code == 200, f"{kind}: {first.text}"
        journals = await db.fetchval(
            "SELECT count(*) FROM tenant_data.ledger_entries WHERE reference_id = $1::uuid", entry)
        assert (await _void(client, kind, entry, request)).status_code == 200, kind
        assert (await _void(client, kind, entry)).status_code == 409, kind
        row = await _row(db, kind, entry)
        assert (row["amount"], row["void_reason"]) == (Decimal("100"), "Typed wrong"), kind
        assert row["voided_at"] and row["voided_by"], kind
        assert await db.fetchval(
            "SELECT count(*) FROM tenant_data.ledger_entries WHERE reference_id = $1::uuid", entry) == journals
        assert await _net(db, entry) == 0, kind
    await _no_difference(db, tenant_id)


async def test_each_kind_is_edited_by_an_admin(shop):  # noqa: F811
    client, db, tenant_id = shop
    for kind in KINDS:
        entry, request = await _money(shop, kind), str(uuid4())
        made = await _edit(client, kind, entry, request)
        assert made.status_code == 201, f"{kind}: {made.text}"
        new = made.json()["id"]
        again = await _edit(client, kind, entry, request)
        assert again.status_code == 201 and again.json()["id"] == new, f"{kind}: {again.text}"
        assert (await _edit(client, kind, entry)).status_code == 409, kind

        old_row, new_row = await _row(db, kind, entry), await _row(db, kind, new)
        assert (old_row["amount"], new_row["amount"]) == (Decimal("100"), Decimal("80")), kind
        assert old_row["voided_at"] and not new_row["voided_at"], kind
        assert str(new_row["replaces_id"]) == entry, kind
        assert await _net(db, entry) == 0 and await _net(db, new) > 0, kind
        assert await db.fetchval(
            "SELECT count(*) FROM tenant_data.audit_log WHERE record_id = $1::uuid"
            " AND old_values->>'amount' LIKE '100%' AND new_values->>'amount' LIKE '80%'"
            " AND new_values->>'edit_reason' = 'Typed wrong'", new) == 1, kind
    await _no_difference(db, tenant_id)


async def test_an_edit_reverses_on_the_old_date_and_a_void_today(shop):  # noqa: F811
    client, db, tenant_id = shop
    for kind in KINDS:
        entry = await _money(shop, kind)
        day = await _backdate(db, entry)
        edited = await _edit(client, kind, entry)
        assert edited.status_code == 201, (kind, edited.text)
        new_id = edited.json()["id"]
        assert await _dates(db, entry) == {day}, kind
        old, new = await _edit_log(db, PATHS[kind][1], new_id)
        assert (Decimal(str(old["amount"])), Decimal(str(new["amount"]))) == (100, 80), kind
        if kind == "transfer":
            continue
        day = await _backdate(db, new_id)
        assert (await _void(client, kind, new_id)).status_code == 200, kind
        assert len(await _dates(db, new_id)) == 2, kind
    await _no_difference(db, tenant_id)


async def test_a_list_keeps_a_replaced_row_under_its_replacement_on_any_page(shop):  # noqa: F811
    client, _, _ = shop
    for kind in ("collection", "supplier_payment", "expense", "transfer"):
        first = await _money(shop, kind)
        second = (await _edit(client, kind, first)).json()["id"]
        third = (await _edit(client, kind, second, amount="70")).json()["id"]
        other = await _money(shop, kind)
        listed = []
        for offset in (0, 1):
            page = await client.get(PATHS[kind][0], params={"limit": 1, "offset": offset})
            if kind == "transfer":  # not paged: the whole list comes each time
                listed = page.json()["items"]
            elif kind == "expense":  # no count header: the page itself holds only what stands
                listed += page.json()["items"]
            else:
                assert page.headers["X-Total-Count"] == "2", kind
                listed += page.json()
        assert {row["id"] for row in listed} == {third, other}, kind
        edited = next(row for row in listed if row["id"] == third)
        assert [row["id"] for row in edited["earlier"]] == [second, first], kind


async def test_two_edits_at_once_save_one_and_a_manager_may_not_edit(shop):  # noqa: F811
    client, db, tenant_id = shop
    _, _, manager = await _staff(client, "manager")
    _, _, cashier = await _staff(client, "cashier")
    for kind in KINDS:
        entry = await _money(shop, kind)
        assert (await _edit(client, kind, entry, headers=manager)).status_code == 403, kind
        if kind != "transfer":
            assert (await _void(client, kind, entry, headers=cashier)).status_code == 403, kind
        both = await asyncio.gather(_edit(client, kind, entry), _edit(client, kind, entry, amount="70"))
        assert sorted(r.status_code for r in both) == [201, 409], f"{kind}: {[r.text for r in both]}"
    await _no_difference(db, tenant_id)


async def test_another_shop_does_not_find_the_row(shop):  # noqa: F811
    client, _, _ = shop
    entries = {kind: await _money(shop, kind) for kind in KINDS}
    other = await seed_demo(_migrate_dsn())
    try:
        login = await client.post(
            f"http://{other['subdomain']}.localhost{T}/auth/login", headers={"Authorization": ""},
            json={"username": other["username"], "password": other["password"]})
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
        for kind, entry in entries.items():
            url = f"http://{other['subdomain']}.localhost{PATHS[kind][0]}/{entry}"
            body = {"reason": "Typed wrong", "request_id": str(uuid4()), "amount": "1"}
            found = await client.patch(url, json=body, headers=headers)
            assert found.status_code == 404, f"{kind}: {found.text}"
    finally:
        await drop_tenant(_migrate_dsn(), other["tenant_id"])


async def test_an_invoice_paid_in_two_parts_is_due_again_after_a_void(shop):  # noqa: F811
    client, db, tenant_id = shop
    invoice = await _invoice(client, await _product(client))
    for amount in ("40", "60"):
        assert (await _pay(client, invoice["id"], amount)).status_code == 201
    listed = (await client.get(f"{INVOICES}/{invoice['id']}/payments")).json()
    forty = next(p["id"] for p in listed if Decimal(p["amount"]) == 40)

    assert (await _void(client, "payment", forty)).status_code == 200
    assert _state(await _get(client, invoice["id"])) == ("partially_paid", Decimal(60), Decimal(40))
    listed = (await client.get(f"{INVOICES}/{invoice['id']}/payments")).json()
    assert [p["void_reason"] for p in listed if p["id"] == forty] == ["Typed wrong"]
    assert (await _pay(client, invoice["id"], "40")).status_code == 201
    assert _state(await _get(client, invoice["id"])) == ("paid", Decimal(100), Decimal(0))
    await _no_difference(db, tenant_id)


async def test_a_payment_is_kept_when_its_refund_would_exceed_what_is_left(shop):  # noqa: F811
    client, db, tenant_id = shop
    product = await _product(client)
    invoice = await _invoice(client, product)
    assert (await _pay(client, invoice["id"], "100")).status_code == 201
    line = (await _get(client, invoice["id"]))["lines"][0]
    returned = await client.post(f"{INVOICES}/returns", json={
        "invoice_id": invoice["id"], "reason": "x", "request_id": str(uuid4()),
        "items": [{"invoice_line_id": line["id"], "product_id": product, "qty": "1"}],
        "refund": {"payment_method": "cash", "request_id": str(uuid4())}})
    assert returned.status_code == 201, returned.text
    paid = (await client.get(f"{INVOICES}/{invoice['id']}/payments")).json()[0]["id"]
    refused = await _void(client, "payment", paid)
    assert refused.status_code == 409, refused.text
    await _no_difference(db, tenant_id)


async def test_an_applied_collection_voided_leaves_the_invoice_due(shop):  # noqa: F811
    client, db, tenant_id = shop
    customer = await _customer(client, "C1")
    invoice = await _invoice(client, await _product(client), customer=customer)
    collected = await _made(client, "/customers/collections", {
        "customer_id": customer, "invoice_id": invoice["id"], "amount": "100", "payment_method": "cash",
        "request_id": str(uuid4())})
    assert _state(await _get(client, invoice["id"]))[0] == "paid"

    assert (await _void(client, "collection", collected["id"])).status_code == 200
    assert _state(await _get(client, invoice["id"])) == ("issued", Decimal(0), Decimal(100))
    await _no_difference(db, tenant_id)


async def test_a_closed_shift_keeps_its_figures(shop):  # noqa: F811
    client, db, tenant_id = shop
    first = await _made(client, "/shifts", {"opening_cash": "500"})
    entry = await _money(shop, "expense")
    closed = await _made(client, f"/shifts/{first['id']}/close", {"counted_cash": "400"})
    second = await _made(client, "/shifts", {"opening_cash": "400"})

    assert (await _void(client, "expense", entry)).status_code == 200
    shifts = {s["id"]: s for s in (await client.get(f"{T}/shifts")).json()["items"]}
    assert shifts[first["id"]]["expected_cash"] == closed["expected_cash"]
    assert shifts[first["id"]]["cash"] == closed["cash"]
    current = (await client.get(f"{T}/shifts/current")).json()
    assert current["shift"]["id"] == second["id"]
    assert Decimal(current["shift"]["expected_cash"]) == Decimal(500)
    await _no_difference(db, tenant_id)


async def test_an_edited_invoice_leaves_one_live_vat_line(shop):  # noqa: F811
    client, db, tenant_id = shop
    product = await _product(client)
    invoice = await _invoice(client, product)
    assert (await _pay(client, invoice["id"], "40")).status_code == 201
    body = {
        "invoice_no": f"E-{uuid4().hex[:8]}", "reason": "Wrong price", "request_id": str(uuid4()),
        "lines": [{"product_id": product, "description": "A", "qty": "1", "unit_price": "90"}],
    }
    url = f"{INVOICES}/{invoice['id']}/replace"
    refused = await client.post(url, json=body)
    assert refused.status_code == 409, refused.text
    day = await _backdate(db, invoice["id"])

    made = await client.post(url, json={**body, "move_payments": True})
    assert made.status_code == 201, made.text
    new = made.json()
    assert (await client.post(url, json={**body, "move_payments": True})).json()["id"] == new["id"]
    assert new["replaces_id"] == invoice["id"]
    assert _state(new) == ("partially_paid", Decimal(40), Decimal(50))
    assert (await _get(client, invoice["id"]))["status"] == "cancelled"
    assert await _dates(db, invoice["id"]) == {day}
    old, new_values = await _edit_log(db, "invoices", new["id"])
    assert (Decimal(str(old["total_amount"])), Decimal(str(new_values["total_amount"]))) == (
        Decimal(str(invoice["total_amount"])), 90)
    assert await db.fetchval(
        "SELECT count(*) FROM tenant_data.invoices WHERE tenant_id = $1 AND status <> 'cancelled'", tenant_id) == 1
    await _no_difference(db, tenant_id)


async def test_a_draft_order_is_changed_and_cancelled(shop):  # noqa: F811
    client, _, _ = shop
    supplier, product = await _supplier(client), await _product(client)
    order = await _made(client, "/procurement/po", {
        "supplier_id": supplier, "po_no": "PO-1", "lines": [{"product_id": product, "qty": "10", "unit_cost": "50"}]})

    changed = await client.patch(f"{T}/procurement/po/{order['id']}", json={
        "po_no": "PO-2", "lines": [{"product_id": product, "qty": "4", "unit_cost": "50"}]})
    assert changed.status_code == 200, changed.text
    assert (changed.json()["po_no"], Decimal(changed.json()["total_amount"])) == ("PO-2", Decimal(200))
    for _ in range(2):
        cancelled = await client.post(f"{T}/procurement/po/{order['id']}/cancel")
        assert cancelled.status_code == 200, cancelled.text
    assert cancelled.json()["status"] == "canceled"
    assert (await client.post(f"{T}/procurement/po/{order['id']}/receive", json={})).status_code == 409
    assert (await client.patch(f"{T}/procurement/po/{order['id']}", json={"po_no": "PO-3"})).status_code == 409
    paid = await client.post(f"{T}/procurement/payments", json={
        "supplier_id": supplier, "po_id": order["id"], "payment_no": "SP-1", "amount": "1",
        "payment_method": "cash"})
    assert paid.status_code == 409, paid.text

    received = await _received_po(client, supplier, product)
    assert (await client.post(f"{T}/procurement/po/{received}/cancel")).status_code == 409


async def test_categories_are_managed(shop):  # noqa: F811
    client, db, tenant_id = shop
    _, _, cashier = await _staff(client, "cashier")
    made = await _made(client, "/expenses/categories", {"name_en": "Snacks", "name_bn": "নাস্তা"})
    url = f"{T}/expenses/categories/{made['id']}"
    renamed = await client.patch(url, json={"name_en": "Tea", "is_active": False})
    assert renamed.status_code == 200, renamed.text
    listed = (await client.get(f"{T}/expenses/categories")).json()
    listed = listed["items"] if isinstance(listed, dict) else listed
    assert [(c["name_en"], c["name_bn"], c["is_active"]) for c in listed if c["id"] == made["id"]] == [
        ("Tea", "নাস্তা", False)]
    refused = await client.post(f"{T}/expenses", json={"category_id": made["id"], "amount": "1"})
    assert refused.status_code == 409, refused.text
    assert (await client.patch(url, json={"name_en": "x"}, headers=cashier)).status_code == 403

    used = await _made(client, "/products/categories", {"name_en": "Rice", "name_bn": "চাল"})
    spare = await _made(client, "/products/categories", {"name_en": "Oil", "name_bn": "তেল"})
    product = await _product(client)
    await db.execute("UPDATE tenant_data.products SET category_id = $1::uuid WHERE id = $2::uuid",
                     used["id"], product)
    products = f"{T}/products/categories"
    assert (await client.patch(f"{products}/{used['id']}", json={"name_en": "Grain"})).status_code == 200
    assert (await client.delete(f"{products}/{used['id']}")).status_code == 409
    assert (await client.delete(f"{products}/{spare['id']}")).status_code == 204


async def test_an_own_password_change_ends_the_other_sessions(shop):  # noqa: F811
    client, _, _ = shop
    _, username, headers = await _staff(client, "cashier")
    url, new = f"{T}/auth/password", "another-secret-9"

    wrong = await client.post(url, json={"current_password": "nope-nope-1", "new_password": new}, headers=headers)
    assert wrong.status_code == 403, wrong.text
    await asyncio.sleep(1.1)  # a token is stamped to the second
    changed = await client.post(url, json={"current_password": PASSWORD, "new_password": new}, headers=headers)
    assert changed.status_code == 200, changed.text
    fresh = {"Authorization": f"Bearer {changed.json()['access_token']}"}
    assert (await client.get(f"{T}/expenses/categories", headers=headers)).status_code == 401
    assert (await client.get(f"{T}/shifts/current", headers=fresh)).status_code == 200
    assert (await _login(client, username, new)).status_code == 200
    assert (await _login(client, username, PASSWORD)).status_code == 401


async def test_a_stock_change_is_edited_by_an_admin(shop):  # noqa: F811
    client, db, tenant_id = shop
    product = await _product(client)
    _, _, manager = await _staff(client, "manager")
    sku = await db.fetchval("SELECT sku FROM tenant_data.products WHERE id = $1::uuid", product)
    added = await client.post(f"{T}/inventory/adjust", json={
        "sku": sku, "qty": "5", "type": "damage", "request_id": str(uuid4())})
    assert added.status_code == 201, added.text
    change = await db.fetchval(
        "SELECT id FROM tenant_data.stock_transactions WHERE product_id = $1::uuid AND quantity IN (5, -5)", product)
    body = {"qty": "3", "reason": "Typed wrong", "request_id": str(uuid4())}
    url = f"{T}/inventory/changes/{change}"
    day = await _backdate(db, change)
    assert (await client.patch(url, json=body, headers=manager)).status_code == 403
    for _ in range(2):
        edited = await client.patch(url, json=body)
        assert edited.status_code == 201, edited.text
    listed = [row for row in (await client.get(f"{T}/inventory/history")).json() if row["product_id"] == product]
    shown = next(row for row in listed if row["earlier"])
    assert [row["id"] for row in shown["earlier"]] == [str(change)]
    assert str(change) not in [row["id"] for row in listed]
    assert await _dates(db, change) == {day}
    old, new = await _edit_log(db, "stock_transactions", shown["id"])
    assert (abs(Decimal(str(old["quantity"]))), abs(Decimal(str(new["quantity"])))) == (5, 3)
    await _no_difference(db, tenant_id)


def _replacement(product, price="90", **extra):
    return {"invoice_no": f"E-{uuid4().hex[:8]}", "reason": "Wrong price", "request_id": str(uuid4()),
            "lines": [{"product_id": product, "description": "A", "qty": "1", "unit_price": price}], **extra}


async def test_a_replaced_walk_in_invoice_keeps_its_buyer(shop):  # noqa: F811
    client, db, _ = shop
    product = await _product(client)
    made = await client.post(INVOICES, json={
        "invoice_no": "W-1", "lines": [{"description": "Freezer", "qty": "1", "unit_price": "100"}]})
    invoice = made.json()["id"]
    assert (await client.post(f"{INVOICES}/{invoice}/issue")).status_code == 200
    await db.execute(
        "UPDATE tenant_data.invoices SET buyer_name_en = 'Rahim', buyer_nid = '1234567890',"
        " buyer_address_bn = 'ঢাকা' WHERE id = $1::uuid", invoice)

    replaced = await client.post(f"{INVOICES}/{invoice}/replace", json=_replacement(product, "200000"))
    assert replaced.status_code == 201, replaced.text
    kept = await db.fetchrow(
        "SELECT buyer_name_en, buyer_nid, buyer_address_bn FROM tenant_data.invoices WHERE id = $1::uuid",
        replaced.json()["id"])
    assert tuple(kept) == ("Rahim", "1234567890", "ঢাকা")


async def test_a_replaced_invoice_keeps_a_number_its_customer_does_not_have(shop):  # noqa: F811
    client, db, _ = shop
    product = await _product(client)
    invoice = await _invoice(client, product, customer=await _customer(client, "C1"))
    await db.execute("UPDATE tenant_data.invoices SET buyer_nid = '1234567890' WHERE id = $1::uuid", invoice["id"])
    replaced = await client.post(f"{INVOICES}/{invoice['id']}/replace", json=_replacement(product, "200000"))
    assert replaced.status_code == 201, replaced.text
    assert replaced.json()["buyer_nid"] == "1234567890"


@pytest.mark.parametrize("amount, applied", [("50", 50), ("80", 60)])
async def test_editing_a_partly_applied_collection_applies_no_more_than_before(shop, amount, applied):  # noqa: F811
    client, db, tenant_id = shop
    await db.execute("SELECT tenant_data.provision_system_accounts($1)", tenant_id)
    customer = await _customer(client, "C1")
    invoice = await _invoice(client, await _product(client), customer=customer)
    # An old collection, made without an invoice: the only kind that can be applied in part.
    staff = await db.fetchval(
        "INSERT INTO tenant_data.staff (tenant_id, username, password_hash, full_name, role)"
        " VALUES ($1, 'old', 'x', 'Old', 'cashier') RETURNING id", tenant_id)
    collection = await db.fetchval(
        "INSERT INTO tenant_data.customer_collections (tenant_id, customer_id, amount, payment_method,"
        " request_id, collected_by) VALUES ($1, $2::uuid, 100, 'cash', $3, $4) RETURNING id",
        tenant_id, customer, uuid4(), staff)
    done = await client.post(f"{T}/customers/collections/{collection}/apply", json={
        "invoice_id": invoice["id"], "amount": "60", "request_id": str(uuid4())})
    assert done.status_code == 200, done.text

    edited = await _edit(client, "collection", collection, amount=amount)
    assert edited.status_code == 201, edited.text
    assert Decimal((await _get(client, invoice["id"]))["amount_paid"]) == applied


async def test_an_edit_does_not_move_money_out_of_a_closed_bank_account(shop):  # noqa: F811
    client, db, tenant_id = shop
    await db.execute("SELECT tenant_data.provision_system_accounts($1)", tenant_id)
    first = (await _made(client, "/accounts/banks", {"name": "First"}))["id"]
    second = (await _made(client, "/accounts/banks", {"name": "Second"}))["id"]
    invoice = await _invoice(client, await _product(client), qty="2")
    paid = await _pay(client, invoice["id"], "100", payment_method="bank", bank_account_id=second)
    assert paid.status_code == 201, paid.text
    entry = await db.fetchval(
        "SELECT id FROM tenant_data.invoice_settlements WHERE invoice_id = $1::uuid", invoice["id"])
    closed = await client.put(f"{T}/accounts/banks/{second}", json={"name": "Second", "is_active": False})
    assert closed.status_code == 200, closed.text
    assert first != second

    refused = await _edit(client, "payment", entry)
    assert refused.status_code == 422, refused.text
    await _no_difference(db, tenant_id)
