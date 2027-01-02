"""A sale's papers and the till show the selling branch's address and phone."""

from __future__ import annotations

import os
from uuid import uuid4

import pytest

from services.statement_pdf import _Paper
from tests.integration.test_pos_e2e import live_settings  # noqa: F401
from tests.integration.test_sale_integrity import _order, _product, _sell, shop  # noqa: F401
from tests.integration.test_staff_access import _change, _staff

pytestmark = pytest.mark.skipif(
    not (
        os.getenv("INTEGRATION_TEST") == "1"
        and os.getenv("MIGRATE_DATABASE_URL")
        and os.getenv("DATABASE_URL")
    ),
    reason="Set INTEGRATION_TEST=1, MIGRATE_DATABASE_URL and DATABASE_URL to run the branch paper checks",
)

T = "/v1/tenant"


async def _branch(client, **details):
    made = await client.post(f"{T}/branches", json={"name": "Ghat Road", "code": uuid4().hex[:6], **details})
    assert made.status_code == 201, made.text
    return made.json()


async def _receipt(client, invoice_id):
    got = await client.get(f"{T}/receipts/{invoice_id}")
    assert got.status_code == 200, got.text
    return got.text


async def _paper(client, path, monkeypatch):
    """The texts written on a PDF, and the file."""
    written: list[str] = []
    real = _Paper.write

    def record(self, text, *args, **kwargs):
        written.append(text)
        return real(self, text, *args, **kwargs)

    monkeypatch.setattr(_Paper, "write", record)
    got = await client.get(f"{T}/{path}")
    monkeypatch.undo()
    assert got.status_code == 200, got.text
    return written, got.content


async def _mushak(client, invoice_id, monkeypatch):
    return await _paper(client, f"invoices/{invoice_id}/mushak", monkeypatch)


@pytest.mark.asyncio
async def test_receipt_till_and_mushak_show_the_branch(shop, monkeypatch):  # noqa: F811
    client, db, _tenant = shop
    saved = await client.patch(f"{T}/settings", json={"address_en": "Head Office Road", "phone": "01700"})
    assert saved.status_code == 200, saved.text
    assert saved.json()["address_on_63"] == "registered_branch"
    branch = await _branch(client, address_en="  3 Ghat  ", phone="01800")
    assert (branch["address_en"], branch["address_bn"], branch["phone"]) == ("3 Ghat", None, "01800")

    product = await _product(client)
    main_sale = await _sell(client, db, _order(product))
    moved = await client.post(f"{T}/inventory/transfer", json={
        "product_id": product, "to_branch_id": branch["id"], "qty": 10, "request_id": str(uuid4()),
    })
    assert moved.status_code in (200, 201), moved.text
    client.headers["X-Shopper-Branch"] = branch["id"]
    sale = await _sell(client, db, _order(product))
    sync = (await client.get(f"{T}/pos/sync")).json()
    del client.headers["X-Shopper-Branch"]

    assert str(sale["branch_id"]) == branch["id"]
    receipt = await _receipt(client, sale["id"])
    assert "3 Ghat" in receipt and "Phone: 01800" in receipt and "Head Office Road" not in receipt
    assert "Head Office Road" in await _receipt(client, main_sale["id"])

    assert sync["shop"]["en"]["header"][:2] == ["3 Ghat", "Phone: 01800"]
    main_sync = (await client.get(f"{T}/pos/sync")).json()
    assert main_sync["shop"]["en"]["header"][0] == "Head Office Road"

    # The Mushak form keeps the registered address; the branch has a line of its own.
    line = "Branch: Ghat Road, 3 Ghat, Phone: 01800"
    top, _pdf = await _mushak(client, sale["id"], monkeypatch)
    assert "Head Office Road" in top and line in top
    # The A4 receipt does the same, in both languages.
    a4, _pdf = await _paper(client, f"receipts/{sale['id']}/pdf", monkeypatch)
    assert "Head Office Road" in a4 and line in a4 and "3 Ghat" not in a4
    a4, _pdf = await _paper(client, f"receipts/{sale['id']}/pdf?lang=bn", monkeypatch)
    assert "শাখা: Ghat Road, 3 Ghat, ফোন: 01800" in a4
    assert not [t for t in (await _mushak(client, main_sale["id"], monkeypatch))[0] if t.startswith("Branch:")]
    # A Bangla branch name is drawn with a Bangla font, not as empty boxes.
    renamed = await client.patch(f"{T}/branches/{branch['id']}", json={"name": "ঘাট রোড"})
    assert renamed.status_code == 200, renamed.text
    top, pdf = await _mushak(client, sale["id"], monkeypatch)
    assert "Branch: ঘাট রোড, 3 Ghat, Phone: 01800" in top and b"NotoSansBengali" in pdf
    # So are the buyer and the items.
    await db.execute(
        "UPDATE tenant_data.invoices SET buyer_name_en = 'রহিম স্টোর', buyer_address_en = 'বাজার রোড' WHERE id = $1",
        sale["id"],
    )
    await db.execute("UPDATE tenant_data.invoice_lines SET description = 'মিনিকেট চাল' WHERE invoice_id = $1", sale["id"])
    written, _pdf = await _mushak(client, sale["id"], monkeypatch)
    assert {"Buyer: রহিম স্টোর", "Address: বাজার রোড", "মিনিকেট চাল"} <= set(written)
    assert (await client.patch(f"{T}/settings", json={"address_on_63": "registered"})).status_code == 200
    assert not [t for t in (await _mushak(client, sale["id"], monkeypatch))[0] if t.startswith("Branch:")]

    # An invoice from before branches prints the shop's details.
    await db.execute("UPDATE tenant_data.invoices SET branch_id = NULL WHERE id = $1", sale["id"])
    assert "Head Office Road" in await _receipt(client, sale["id"])


@pytest.mark.asyncio
async def test_branch_details_are_optional_and_the_manager_is_active_staff(shop):  # noqa: F811
    client, _db, _tenant = shop
    branch = await _branch(client)
    assert [branch[k] for k in ("address_en", "address_bn", "phone", "manager_id")] == [None] * 4
    staff_id, _username, _auth = await _staff(client, "manager")
    url = f"{T}/branches/{branch['id']}"

    assert (await client.patch(url, json={"manager_id": str(uuid4())})).status_code == 400
    set_ = await client.patch(url, json={"manager_id": staff_id, "phone": "018", "address_bn": "৩ ঘাট"})
    assert set_.status_code == 200, set_.text
    assert set_.json()["manager_id"] == staff_id

    # A name change keeps the rest; a manager disabled later does not block it.
    assert (await _change(client, staff_id, is_active=False)).status_code == 200
    renamed = await client.patch(url, json={"name": "New name", "manager_id": staff_id})
    assert renamed.status_code == 200, renamed.text
    assert renamed.json()["phone"] == "018"
    cleared = await client.patch(url, json={"phone": "  ", "manager_id": None})
    assert (cleared.json()["phone"], cleared.json()["manager_id"]) == (None, None)
    assert cleared.json()["address_bn"] == "৩ ঘাট"
    assert (await client.patch(url, json={"manager_id": staff_id})).status_code == 400


@pytest.mark.asyncio
async def test_branch_staff_cannot_open_another_branchs_papers(shop):  # noqa: F811
    client, db, _tenant = shop
    product = await _product(client)
    branch = await _branch(client)
    moved = await client.post(f"{T}/inventory/transfer", json={
        "product_id": product, "to_branch_id": branch["id"], "qty": 10, "request_id": str(uuid4()),
    })
    assert moved.status_code in (200, 201), moved.text
    own = await _sell(client, db, _order(product))
    client.headers["X-Shopper-Branch"] = branch["id"]
    theirs = await _sell(client, db, _order(product))
    del client.headers["X-Shopper-Branch"]

    _, _, cashier = await _staff(client, "cashier")  # no branch set: the main one
    papers = ("receipts/{}", "receipts/{}/pdf", "receipts/{}/challan", "invoices/{}/mushak",
              "invoices/{}", "invoices/{}/qr", "invoices/{}/bangla-qr")
    for path in papers:
        url = f"{T}/{path.format(theirs['id'])}"
        refused = await client.get(url, headers=cashier)
        assert refused.status_code == 403, f"{path}: {refused.status_code}"
        mine = await client.get(f"{T}/{path.format(own['id'])}", headers=cashier)
        assert mine.status_code != 403, path
        assert (await client.get(url)).status_code != 403, path
    listed = [row["id"] for row in (await client.get(f"{T}/invoices", headers=cashier)).json()]
    assert listed == [str(own["id"])]
    assert {row["id"] for row in (await client.get(f"{T}/invoices")).json()} == {str(own["id"]), str(theirs["id"])}
    link = f"{T}/invoices/{{}}/checkout-link"
    assert (await client.post(link.format(theirs["id"]), headers=cashier)).status_code == 403
    assert (await client.post(link.format(own["id"]), headers=cashier)).status_code != 403
