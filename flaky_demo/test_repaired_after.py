"""Repaired version of flaky_demo/unstable_before.py.

Repair: isolation. Every test receives its own Bookstore from a function-scoped
fixture, so no test can see state left behind by another test, and the
outcome no longer depends on execution order.
"""
import pytest

from bookstore.orders import Bookstore


@pytest.fixture
def shop():
    return Bookstore({'BOOK': 3})      # fresh object per test


def test_place_reserves_stock(shop):
    shop.place('O1', 'BOOK', 2, 1000)
    assert shop.stock['BOOK'] == 1


def test_new_shop_is_empty(shop):
    assert shop.stock == {'BOOK': 3}
    assert shop.orders == {}


def test_unknown_order_raises(shop):
    with pytest.raises(KeyError):
        shop.ship('NOPE')
