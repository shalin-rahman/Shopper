"""The standard catalog data and the choice of what to import."""

from decimal import Decimal

import pytest
from fastapi import HTTPException

from routers.catalog import CatalogImport, _pick
from schemas import ProductCreate
from services.brand_data import _BRANDS, _ITEMS, MANUFACTURERS, manufacturer_of
from services.catalog_data import CATEGORIES, EXPENSE_CATEGORIES
from utils.codes import barcode_for_sku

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


def test_branded_items_keep_apart_from_the_generic_ones():
    branded = [i for i in ITEMS if i["brand"]]
    assert len(branded) == sum(len(block.strip().splitlines()) for block in _ITEMS.values())
    assert set(_ITEMS) <= {c["slug"] for c in CATEGORIES}
    assert all("-B" in i["sku"] and i["manufacturer"] for i in branded)
    assert not [i for i in ITEMS if not i["brand"] and (i["manufacturer"] or "-B0" in i["sku"])]


def test_barcodes_made_from_the_skus_are_unique():
    codes = [barcode_for_sku(i["sku"]) for i in ITEMS]
    assert len(codes) == len(set(codes))


def test_a_brand_names_its_manufacturer():
    listed = [b.strip().lower() for line in _BRANDS.strip().splitlines() for b in line.split("|")[1].split(",")]
    assert len(listed) == len(set(listed)) == len(MANUFACTURERS)
    assert manufacturer_of(" radhuni ") == "Square Food & Beverage"
    assert manufacturer_of("Own label") is None and manufacturer_of(None) is None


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
