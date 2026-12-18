"""INTENTIONALLY ORDER-DEPENDENT tests (the "before" state of the demo).

This file is deliberately *not* named test_*.py and lives outside tests/, so it
is never collected by the real suite. Run it only via flaky_demo/run_flaky_demo.py.

Cause of the instability: all tests share ONE module-level Bookstore object.
test_place_reserves_stock mutates it (stock 3 -> 1 and stores order 'O1').
test_new_shop_is_empty silently assumes it runs on a fresh shop, so it passes
only when it executes before the polluter. Under a test-order
randomiser (pytest-randomly, pytest-xdist distribution, -k selections, re-runs
of a single test) the outcome therefore varies from run to run.
"""
import pytest

from bookstore.orders import Bookstore

SHOP = Bookstore({'BOOK': 3})          # shared mutable state  <-- root cause


def test_place_reserves_stock():       # polluter
    SHOP.place('O1', 'BOOK', 2, 1000)
    assert SHOP.stock['BOOK'] == 1


def test_new_shop_is_empty():          # victim (read-only, assumes a fresh shop)
    assert SHOP.stock == {'BOOK': 3}
    assert SHOP.orders == {}


def test_unknown_order_raises():       # independent bystander
    with pytest.raises(KeyError):
        SHOP.ship('NOPE')
