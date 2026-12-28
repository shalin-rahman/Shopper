"""What goods cost when they arrive: parts of an order, other cost, and VAT that is claimed or not."""

from decimal import Decimal
from uuid import UUID

from services.purchase_receipts import ReceivedLine, goods_value, set_costs, share_cost

D = Decimal


def _line(qty, value, vat="0"):
    return ReceivedLine(UUID(int=1), UUID(int=2), D(qty), D(value), price=D(value) / D(qty), vat_amount=D(vat))


def test_parts_of_a_line_add_up_to_its_total():
    before_qty, before_value = D("0"), D("0")
    for _ in range(3):
        before_value += goods_value(D("100"), D("3"), before_qty, before_value, D("1"), 2)
        before_qty += 1
    assert before_value == D("100")


def test_part_of_a_line_is_rounded_as_the_shop_rounds_a_line():
    assert goods_value(D("100"), D("3"), D("0"), D("0"), D("1"), 2) == D("33.33")
    assert goods_value(D("100"), D("3"), D("0"), D("0"), D("1"), 0) == D("33")


def test_other_cost_is_shared_by_value_without_losing_a_paisa():
    assert share_cost(D("10"), [D("1"), D("1"), D("1")]) == [D("3.33"), D("3.34"), D("3.33")]
    assert share_cost(D("30"), [D("100"), D("200")]) == [D("10"), D("20")]


def test_claimed_vat_is_not_in_the_cost():
    line = _line("10", "100", vat="15")
    set_costs([line], D("20"), vat_claimed=True)
    assert line.unit_cost == D("12")


def test_vat_that_cannot_be_claimed_is_in_the_cost():
    line = _line("10", "100", vat="15")
    set_costs([line], D("20"), vat_claimed=False)
    assert line.unit_cost == D("13.5")


def test_free_goods_share_the_other_cost_by_quantity():
    lines = [_line("1", "0"), _line("3", "0")]
    set_costs(lines, D("8"), vat_claimed=False)
    assert [line.other_cost for line in lines] == [D("2"), D("6")]
