"""Staff details, and salary paid as an expense that only the admin sees by name (R3)."""

from __future__ import annotations

import os
from decimal import Decimal
from uuid import uuid4

import pytest

from core.clock import shop_today
from scripts.check_books import check_shop
from tests.integration.test_pos_e2e import live_settings  # noqa: F401
from tests.integration.test_sale_integrity import shop  # noqa: F401
from tests.integration.test_staff_access import _staff

pytestmark = pytest.mark.skipif(
    not (
        os.getenv("INTEGRATION_TEST") == "1"
        and os.getenv("MIGRATE_DATABASE_URL")
        and os.getenv("DATABASE_URL")
    ),
    reason="Set INTEGRATION_TEST=1, MIGRATE_DATABASE_URL and DATABASE_URL to run the pay checks",
)

T = "/v1/tenant"
D = Decimal
NAME = "Rahima Khatun"


async def _paid_person(client, salary="12345"):
    staff_id, _username, _headers = await _staff(client, "cashier")
    changed = await client.patch(f"{T}/staff/{staff_id}", json={"full_name": NAME, "monthly_salary": salary})
    assert changed.status_code == 200, changed.text
    return staff_id


def _payment(amount, kind, **more):
    return {"amount": amount, "pay_kind": kind, "pay_month": shop_today().isoformat(),
            "payment_method": "cash", "request_id": str(uuid4())} | more


async def _left(client, staff_id):
    got = await client.get(f"{T}/staff/pay", params={"month": shop_today().isoformat()})
    assert got.status_code == 200, got.text
    (row,) = [r for r in got.json()["items"] if r["staff_id"] == staff_id]
    return D(str(row["paid"])), D(str(row["left"]))


@pytest.mark.asyncio
async def test_advance_then_the_rest_leaves_nothing_and_counts_once(shop):  # noqa: F811
    client, db, tenant = shop
    staff_id = await _paid_person(client)
    path = f"{T}/staff/{staff_id}/payments"

    advance = _payment("2000", "advance")
    first = await client.post(path, json=advance)
    assert first.status_code == 201, first.text
    again = await client.post(path, json=advance)
    assert again.status_code == 201 and again.json()["id"] == first.json()["id"]
    assert (await client.post(path, json=advance | {"amount": "3000"})).status_code == 409
    assert await _left(client, staff_id) == (D("2000"), D("10345"))

    assert (await client.post(path, json=_payment("10345", "salary"))).status_code == 201
    assert await _left(client, staff_id) == (D("12345"), D("0"))

    today = shop_today().isoformat()
    report = await client.get(f"{T}/books/profit-loss", params={"date_from": today, "date_to": today})
    assert D(str(report.json()["expenses_total"])) == D("12345")
    assert await check_shop(db, tenant) == []

    # More than is left is the admin's choice, not an error.
    assert (await client.post(path, json=_payment("5", "advance"))).status_code == 201
    assert await _left(client, staff_id) == (D("12350"), D("-5"))


@pytest.mark.asyncio
async def test_only_the_admin_sees_who_was_paid(shop):  # noqa: F811
    client, _db, _tenant = shop
    staff_id = await _paid_person(client)
    path = f"{T}/staff/{staff_id}/payments"
    typed = _payment("2000", "advance", description=f"for {NAME}")
    assert (await client.post(path, json=typed)).status_code == 201
    assert (await client.post(path, json=_payment("10345", "salary"))).status_code == 201

    today = shop_today().isoformat()
    dates = {"date_from": today, "date_to": today}
    own = (await client.get(f"{T}/expenses", params=dates)).json()["items"]
    assert [r["paid_staff_name"] for r in own] == [NAME, NAME]
    listed = (await client.get(f"{T}/staff")).json()["items"]
    assert D(str(next(r for r in listed if r["id"] == staff_id)["monthly_salary"])) == D("12345")

    for role in ("manager", "accountant", "cashier"):
        _id, _username, auth = await _staff(client, role)
        got = await client.get(f"{T}/expenses", params=dates, headers=auth)
        (line,) = got.json()["items"]
        assert (line["description"], D(str(line["amount"]))) == ("Salary", D("12345")), role
        assert line["paid_staff_id"] is None and line["staff_id"] is None
        assert NAME not in got.text and staff_id not in got.text
        assert (await client.get(f"{T}/staff/pay", params={"month": today}, headers=auth)).status_code == 403
        assert (await client.post(path, json=_payment("1", "advance"), headers=auth)).status_code == 403
        if role == "cashier":
            continue
        for account in ("1000", "5001"):
            journal = await client.get(
                f"{T}/books/ledger", params=dates | {"account": account}, headers=auth)
            assert journal.status_code == 200 and NAME not in journal.text, role
            assert {r["description"] for r in journal.json()["lines"]} == {"Salary"}
        if role == "manager":
            staff = await client.get(f"{T}/staff", headers=auth)
            assert "monthly_salary" not in staff.text and "phone" in staff.text


@pytest.mark.asyncio
async def test_new_details_are_trimmed_and_optional(shop):  # noqa: F811
    client, _db, _tenant = shop
    staff_id, _username, _headers = await _staff(client, "cashier")

    async def row():
        listed = (await client.get(f"{T}/staff")).json()["items"]
        return next(r for r in listed if r["id"] == staff_id)

    assert (await row())["phone"] is None and (await row())["monthly_salary"] is None
    details = {"phone": " 01711000000 ", "email": "r@example.com", "address": "Munshiganj",
               "joined_on": "2026-01-05", "emergency_contact": "Brother 01811000000"}
    assert (await client.patch(f"{T}/staff/{staff_id}", json=details)).status_code == 200
    saved = await row()
    assert saved["phone"] == "01711000000" and saved["joined_on"] == "2026-01-05"
    assert (await client.patch(f"{T}/staff/{staff_id}", json={"phone": "  "})).status_code == 200
    saved = await row()
    assert saved["phone"] is None and saved["address"] == "Munshiganj"
