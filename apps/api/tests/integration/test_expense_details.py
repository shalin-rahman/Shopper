"""R7: payee and bill number, a receipt photo, and monthly templates."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from uuid import uuid4

from core.clock import shop_today
from tests.integration.seed import drop_tenant, seed_demo
from tests.integration.test_pos_e2e import _migrate_dsn, live_settings  # noqa: F401
from tests.integration.test_role_matrix import _staff
from tests.integration.test_sale_integrity import pytestmark, shop  # noqa: F401  (fixture)

T = "/v1/tenant/expenses"
JPEG = b"\xff\xd8\xff\xe0 receipt \xff\xd9"
PNG = b"\x89PNG\r\n\x1a\n receipt"


async def _category(db, tenant) -> str:
    return str(await db.fetchval(
        "INSERT INTO tenant_data.expense_categories (tenant_id, name_en, name_bn)"
        " VALUES ($1, 'Rent', 'Rent') RETURNING id", tenant))


async def _spend(client, category, **more) -> str:
    made = await client.post(T, json={"category_id": category, "amount": "100", **more})
    assert made.status_code == 201, made.text
    return made.json()["id"]


async def _attach(client, expense, data, **more):
    return await client.put(f"{T}/{expense}/receipt", files={"file": ("r.jpg", data, "image/jpeg")}, **more)


async def _row(client, expense) -> dict:
    listed = (await client.get(T)).json()["items"]
    return next(r for r in listed if r["id"] == expense)


async def test_payee_and_bill_number_are_optional_and_trimmed(shop):  # noqa: F811
    client, db, tenant = shop
    category = await _category(db, tenant)

    named = await _row(client, await _spend(client, category, payee="  Karim  ", reference_no=" B-7 "))
    plain = await _row(client, await _spend(client, category, payee="   "))

    assert (named["payee"], named["reference_no"], named["has_receipt"]) == ("Karim", "B-7", False)
    assert (plain["payee"], plain["reference_no"]) == (None, None)


async def test_a_receipt_is_told_by_its_content(shop):  # noqa: F811
    client, db, tenant = shop
    expense = await _spend(client, await _category(db, tenant))

    for data in (b"<html>not a photo</html>", JPEG + b"0" * (300 * 1024)):
        assert (await _attach(client, expense, data)).status_code == 422
    assert (await client.get(f"{T}/{expense}/receipt")).status_code == 404

    assert (await _attach(client, expense, PNG)).status_code == 204
    got = await client.get(f"{T}/{expense}/receipt")
    assert (got.content, got.headers["content-type"]) == (PNG, "image/png")
    assert got.headers["x-content-type-options"] == "nosniff"
    assert (await _row(client, expense))["has_receipt"] is True
    # The bytes stay out of the change log.
    assert not await db.fetchval(
        "SELECT count(*) FROM tenant_data.audit_log WHERE tenant_id = $1 AND table_name = 'tenant_data.expense_receipts'", tenant)


async def test_only_a_manager_replaces_a_receipt(shop):  # noqa: F811
    client, db, tenant = shop
    expense = await _spend(client, await _category(db, tenant))
    _id, _name, cashier = await _staff(client, "cashier")

    assert (await _attach(client, expense, JPEG, headers=cashier)).status_code == 204
    # The same photo again, as after a lost answer.
    assert (await _attach(client, expense, JPEG, headers=cashier)).status_code == 204
    assert (await _attach(client, expense, PNG, headers=cashier)).status_code == 409
    assert (await _attach(client, expense, PNG)).status_code == 204


async def test_another_shop_does_not_get_the_photo(shop):  # noqa: F811
    client, db, tenant = shop
    other = (await seed_demo(_migrate_dsn()))
    try:
        foreign = await db.fetchval(
            "INSERT INTO tenant_data.expenses (tenant_id, category_id, amount)"
            " VALUES ($1, $2::text::uuid, 1) RETURNING id",
            other["tenant_id"], await _category(db, other["tenant_id"]))
        await db.execute(
            "INSERT INTO tenant_data.expense_receipts (expense_id, tenant_id, mime, data)"
            " VALUES ($1, $2, 'image/jpeg', $3)", foreign, other["tenant_id"], JPEG)

        assert (await client.get(f"{T}/{foreign}/receipt")).status_code == 404
        assert (await _attach(client, foreign, PNG)).status_code == 404
    finally:
        await drop_tenant(_migrate_dsn(), other["tenant_id"])


async def test_a_template_makes_one_expense_a_month(shop):  # noqa: F811
    client, db, tenant = shop
    category = await _category(db, tenant)
    made = await client.post(f"{T}/templates", json={
        "category_id": category, "amount": "8000", "payee": "Landlord", "method": "bank", "day_of_month": 31})
    assert made.status_code == 201, made.text
    template = made.json()["id"]

    [due] = (await client.get(f"{T}/templates/due")).json()
    when = date.fromisoformat(due["due_date"])
    assert when.month == shop_today().month
    # Day 31 is the last day, also of a shorter month.
    assert date.fromordinal(when.toordinal() + 1).day == 1

    path = f"{T}/templates/{template}/record"
    first = await client.post(path, json={"amount": "8200"})
    assert first.status_code == 201, first.text
    assert (await client.post(path, json={})).status_code == 409
    assert (await client.get(f"{T}/templates/due")).json() == []

    row = await _row(client, first.json()["id"])
    assert (Decimal(str(row["amount"])), row["payee"], row["payment_method"]) == (8200, "Landlord", "bank")
    assert row["expense_date"] == shop_today().isoformat()
    posted = await db.fetchval(
        "SELECT SUM(debit) FROM tenant_data.ledger_entries WHERE tenant_id = $1 AND reference_id = $2::text::uuid",
        tenant, row["id"])
    assert posted == 8200


async def test_a_template_switched_off_is_not_due(shop):  # noqa: F811
    client, db, tenant = shop
    body = {"category_id": await _category(db, tenant), "amount": "5", "day_of_month": 1}
    template = (await client.post(f"{T}/templates", json=body)).json()["id"]

    assert (await client.put(f"{T}/templates/{template}", json={**body, "is_active": False})).status_code == 200
    assert (await client.get(f"{T}/templates/due")).json() == []
    assert (await client.post(f"{T}/templates/{template}/record", json={})).status_code == 404
    assert (await client.post(f"{T}/templates/{uuid4()}/record", json={})).status_code == 404
    assert (await client.post(f"{T}/templates", json={**body, "category_id": str(uuid4())})).status_code == 404
