"""Shared fixtures and the traceability-matrix export hook.

Every fixture returns a *fresh* object, so no test can observe state left
behind by another test (independent fixtures, as required by the brief).
"""
import csv

import pytest

from bookstore.orders import Bookstore


INITIAL_STOCK = {'BOOK': 10, 'PEN': 3, 'EMPTY': 0}


@pytest.fixture
def shop():
    """A new bookstore with three SKUs, one of them out of stock."""
    return Bookstore(dict(INITIAL_STOCK))


@pytest.fixture
def placed(shop):
    """A shop holding one PLACED order 'O1' (2 x BOOK at 1,000 cents)."""
    shop.place('O1', 'BOOK', 2, 1000)
    return shop


@pytest.fixture
def shipped(placed):
    placed.ship('O1')
    return placed


@pytest.fixture
def cancelled(placed):
    placed.cancel('O1')
    return placed


def snapshot(shop):
    """Deep-enough copy of the observable state of a Bookstore."""
    return dict(shop.stock), {oid: dict(o) for oid, o in shop.orders.items()}


# --- traceability export -----------------------------------------------------

def pytest_addoption(parser):
    parser.addoption('--trace-matrix', action='store', default=None,
                     help='write a CSV mapping each collected test to its requirement IDs')


# The starter tests must stay unchanged, so their requirement mapping lives here.
STARTER_TRACE = {'test_standard_shipping': ('PR-5',),
                 'test_order_reduces_stock': ('OR-7',)}


def pytest_collection_modifyitems(config, items):
    for item in items:
        if item.name in STARTER_TRACE and item.module.__name__.endswith('test_starter'):
            item.add_marker(pytest.mark.req(*STARTER_TRACE[item.name]))
    path = config.getoption('--trace-matrix')
    if not path:
        return
    with open(path, 'w', newline='') as fh:
        writer = csv.writer(fh)
        writer.writerow(['test', 'requirements'])
        for item in items:
            reqs = []
            for mark in item.iter_markers('req'):
                reqs.extend(mark.args)
            writer.writerow([item.nodeid, ' '.join(sorted(set(reqs)))])
