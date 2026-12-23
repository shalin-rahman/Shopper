"""The standard catalog data and the choice of what to import."""

from decimal import Decimal

import pytest
from fastapi import HTTPException

from routers.catalog import CatalogImport, _pick
from schemas import ProductCreate
from services.catalog_data import CATEGORIES, EXPENSE_CATEGORIES

ITEMS = [i for c in CATEGORIES for i in c["items"]]


def test_skus_slugs_and_names_are_unique():
    for values in (
        [i["sku"] for i in ITEMS],
        [c["slug"] for c in CATEGORIES],
        [i["name_en"] for i in ITEMS],
        [e["name_en"] for e in EXPENSE_CATEGORIES],
    ):
        assert len(values) == len(set(values))


def test_every_item_is_a_valid_product():
    for item in ITEMS:
        ProductCreate(**item)


def test_sku_comes_from_the_position():
    assert CATEGORIES[0]["items"][0]["sku"] == "STD-RIC-001"


def test_pick_all():
    assert sum(len(items) for _, items in _pick(CatalogImport(all=True))) == len(ITEMS)


def test_pick_one_category_and_one_item_elsewhere():
    picked = _pick(CatalogImport(categories=["pulses"], skus=["STD-RIC-002"]))
    assert [(c["slug"], len(items)) for c, items in picked] == [("rice-flour", 1), ("pulses", 10)]


@pytest.mark.parametrize(
    "body",
    [
        CatalogImport(categories=["nope"]),
        CatalogImport(skus=["STD-RIC-999"]),
        CatalogImport(skus=["STD-RIC-001"], prices={"STD-RIC-001": Decimal("0")}),
    ],
)
def test_pick_rejects_bad_input(body):
    with pytest.raises(HTTPException) as err:
        _pick(body)
    assert err.value.status_code == 422
