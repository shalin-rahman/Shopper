"""Lines by pack: what a line may hold, and how it prints."""

from decimal import Decimal
from uuid import uuid4

import pytest
from pydantic import ValidationError

from routers.inventory import StockReceiveRequest
from routers.pos import OfflinePunchLine
from schemas import InvoiceLineCreate, PackUpdate, POLineCreate
from services.packs import paper_price, paper_qty, piece_price

D = Decimal
PRODUCT, PACK = uuid4(), uuid4()


def _invoice_line(**fields):
    return InvoiceLineCreate(product_id=PRODUCT, description="Soap", **fields)


def _po_line(**fields):
    return POLineCreate(product_id=PRODUCT, **fields)


@pytest.mark.parametrize("make, base, pack", [
    (_invoice_line, {"qty": 1, "unit_price": 5}, {"pack_qty": 2, "pack_price": 100}),
    (_po_line, {"qty": 1, "unit_cost": 5}, {"pack_qty": 2, "pack_cost": 100}),
])
def test_a_line_is_in_base_units_or_in_packs_and_never_both(make, base, pack):
    assert make(**base).amount() == 5
    assert make(pack_id=PACK, **pack).amount() == 200
    for wrong in ({}, {"qty": 1}, pack, {**base, **pack}, {"pack_id": PACK, **base}, {"pack_id": PACK, "pack_qty": 2},
                  {"pack_id": PACK, **pack, "qty": 48}, {"pack_id": PACK, **pack, "pack_qty": "1.5"}):
        with pytest.raises(ValidationError):
            make(**wrong)


def test_a_pack_on_an_invoice_needs_its_product():
    with pytest.raises(ValidationError):
        InvoiceLineCreate(description="x", pack_id=PACK, pack_qty=1, pack_price=1)


def test_a_purchase_line_is_in_whole_paisa_and_its_cost_has_4_decimals():
    assert _po_line(qty="1.255", unit_cost="99.99").amount() == D("125.49")
    with pytest.raises(ValidationError):
        _po_line(qty=1, unit_cost="1.23456")
    with pytest.raises(ValidationError):
        StockReceiveRequest(sku="A", qty=1, unit_cost="1.23456")


@pytest.mark.parametrize("fields, message", [
    ({"pack_id": PACK, "pack_qty": 1, "unit_cost": 5}, "Give pack_cost with a pack"),
    ({"qty": 1, "pack_cost": 5}, "Give pack_cost with a pack"),
    ({"pack_id": PACK, "pack_qty": 1, "paid_by": "cash"}, "need a unit cost"),
])
def test_received_packs_take_the_cost_of_a_pack(fields, message):
    with pytest.raises(ValidationError, match=message):
        StockReceiveRequest(sku="A", **fields)


def _till_line(**fields):
    return OfflinePunchLine.model_validate({
        "productId": str(PRODUCT), "productName": "Soap", "quantity": "48", "unitPrice": "4.17",
        "packId": str(PACK), "packQty": "2", "packPrice": "100", **fields})


def test_the_till_sends_pieces_and_the_money_comes_from_the_pack():
    line = _till_line()
    assert (line.amount(), line.pack_factor, line.stored_price) == (D(200), D(24), D("4.1667"))
    for wrong in ({"packQty": None}, {"packPrice": None}, {"packId": None}, {"packQty": "1.5"}, {"quantity": "2"},
                  {"packQty": "3", "quantity": "10"}):
        with pytest.raises(ValidationError):
            _till_line(**wrong)


def test_a_used_name_cannot_be_emptied():
    assert PackUpdate(is_active=False).model_dump(exclude_unset=True) == {"is_active": False}
    assert PackUpdate(barcode="", sell_price=None).model_dump(exclude_unset=True) == {"barcode": None, "sell_price": None}
    for wrong in ({"name_en": " "}, {"name_bn": None}, {"factor": None}, {"is_active": None}, {"factor": 1}):
        with pytest.raises(ValidationError):
            PackUpdate(**wrong)


def test_papers_show_packs_with_their_own_price():
    line = {"pack_id": PACK, "pack_qty": D("2.0000"), "pack_name_en": "box", "pack_name_bn": "বক্স", "unit": "pcs",
            "qty": D("24.0000"), "unit_price": piece_price(D(50), D(12)), "line_total": D("107.5"), "vat_amount": D("7.5")}
    assert paper_qty(line) == "2 box (24 pcs)" and paper_qty(line, True) == "2 বক্স (24 pcs)"
    assert paper_price(line) == D(50)
    piece = {"pack_id": None, "qty": D("1.5000"), "unit_price": D("4.17")}
    assert paper_qty(piece) == "1.5" and paper_price(piece) == D("4.17")
