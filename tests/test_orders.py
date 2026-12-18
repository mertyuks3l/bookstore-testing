"""Inventory and order-lifecycle tests derived from the Phase A designs.

Requirement IDs (docs/traceability.md):
  OR-1 order ID must be unique
  OR-2 SKU must exist
  OR-3 quantity must be positive
  OR-4 unit price must be positive
  OR-5 sufficient stock required; ordering exactly the available stock is allowed
  OR-6 invalid orders raise ValueError and change neither inventory nor orders
  OR-7 success: stock decreases by quantity, total stored, status PLACED
  LC-1 only PLACED orders can be shipped or cancelled
  LC-2 ship: PLACED -> SHIPPED, stock unchanged
  LC-3 cancel: PLACED -> CANCELLED, reserved stock restored exactly once
  LC-4 SHIPPED / CANCELLED are terminal; invalid transitions raise ValueError
       and change neither state nor inventory
  LC-5 shipping or cancelling an unknown order ID raises KeyError
"""
import pytest

from bookstore.orders import Bookstore
from bookstore.pricing import order_total
from conftest import INITIAL_STOCK, snapshot


# --- OR-7: successful placement ----------------------------------------------

@pytest.mark.req('OR-7')
def test_successful_order_records_placed_order(shop):
    shop.place('O1', 'BOOK', 2, 1000)
    assert shop.stock['BOOK'] == 8
    assert shop.orders['O1'] == {'sku': 'BOOK', 'quantity': 2,
                                 'total': 3000, 'status': 'PLACED'}


@pytest.mark.req('OR-7')
def test_successful_order_leaves_other_skus_untouched(shop):
    shop.place('O1', 'BOOK', 2, 1000)
    assert shop.stock['PEN'] == INITIAL_STOCK['PEN']
    assert shop.stock['EMPTY'] == INITIAL_STOCK['EMPTY']


@pytest.mark.req('OR-7', 'PR-6')
@pytest.mark.parametrize('qty, price, flags, expected_total', [
    (1, 1, {}, 1001),                                          # minimum valid values
    (3, 1000, {'coupon': True, 'express': True}, 4350),
    (5, 2000, {'premium': True}, 9000),                        # subtotal 10,000 -> 15%
    (10, 1500, {}, 15000),                                     # free shipping
    (4, 2500, {'premium': True, 'coupon': True}, 9000),
])
def test_stored_total_matches_pricing_rules(shop, qty, price, flags, expected_total):
    shop.place('O1', 'BOOK', qty, price, **flags)
    assert shop.orders['O1']['total'] == expected_total
    assert expected_total == order_total(qty * price, flags.get('premium', False),
                                         flags.get('coupon', False),
                                         flags.get('express', False))


@pytest.mark.req('OR-7')
def test_consecutive_orders_accumulate_stock_reduction(shop):
    shop.place('O1', 'BOOK', 2, 1000)
    shop.place('O2', 'BOOK', 3, 1000)
    shop.place('O3', 'PEN', 1, 500)
    assert shop.stock == {'BOOK': 5, 'PEN': 2, 'EMPTY': 0}
    assert set(shop.orders) == {'O1', 'O2', 'O3'}
    assert all(o['status'] == 'PLACED' for o in shop.orders.values())


# --- OR-5: stock boundaries (BVA: stock-1, stock, stock+1) --------------------

@pytest.mark.req('OR-5', 'OR-7')
@pytest.mark.parametrize('sku, qty', [('BOOK', 9), ('BOOK', 10), ('PEN', 3), ('PEN', 1)])
def test_quantity_up_to_available_stock_is_accepted(shop, sku, qty):
    shop.place('O1', sku, qty, 100)
    assert shop.stock[sku] == INITIAL_STOCK[sku] - qty
    assert shop.orders['O1']['status'] == 'PLACED'


@pytest.mark.req('OR-5')
def test_ordering_exact_stock_empties_it_and_blocks_further_orders(shop):
    shop.place('O1', 'PEN', 3, 100)
    assert shop.stock['PEN'] == 0
    with pytest.raises(ValueError):
        shop.place('O2', 'PEN', 1, 100)
    assert shop.stock['PEN'] == 0
    assert 'O2' not in shop.orders


# --- OR-1..OR-6: invalid orders -------------------------------------------------

INVALID_ORDERS = [
    pytest.param('NOPE', 1, 100, id='OR-2 unknown SKU',
                 marks=pytest.mark.req('OR-2')),
    pytest.param('book', 1, 100, id='OR-2 SKU is case sensitive',
                 marks=pytest.mark.req('OR-2')),
    pytest.param('BOOK', 0, 100, id='OR-3 quantity 0',
                 marks=pytest.mark.req('OR-3')),
    pytest.param('BOOK', -1, 100, id='OR-3 quantity -1',
                 marks=pytest.mark.req('OR-3')),
    pytest.param('BOOK', 1, 0, id='OR-4 unit price 0',
                 marks=pytest.mark.req('OR-4')),
    pytest.param('BOOK', 1, -1, id='OR-4 unit price -1',
                 marks=pytest.mark.req('OR-4')),
    pytest.param('BOOK', 11, 100, id='OR-5 stock+1',
                 marks=pytest.mark.req('OR-5')),
    pytest.param('PEN', 4, 100, id='OR-5 PEN stock+1',
                 marks=pytest.mark.req('OR-5')),
    pytest.param('EMPTY', 1, 100, id='OR-5 zero stock',
                 marks=pytest.mark.req('OR-5')),
]


@pytest.mark.req('OR-6')
@pytest.mark.parametrize('sku, qty, price', INVALID_ORDERS)
def test_invalid_order_is_rejected_without_side_effects(shop, sku, qty, price):
    before = snapshot(shop)
    with pytest.raises(ValueError):
        shop.place('O1', sku, qty, price)
    assert snapshot(shop) == before


@pytest.mark.req('OR-6')
@pytest.mark.parametrize('sku, qty, price', INVALID_ORDERS)
def test_invalid_order_after_valid_one_keeps_existing_state(placed, sku, qty, price):
    before = snapshot(placed)
    with pytest.raises(ValueError):
        placed.place('O2', sku, qty, price)
    assert snapshot(placed) == before


@pytest.mark.req('OR-1', 'OR-6')
@pytest.mark.parametrize('state_fixture', ['placed', 'shipped', 'cancelled'])
def test_duplicate_order_id_rejected_in_every_state(request, state_fixture):
    shop = request.getfixturevalue(state_fixture)
    before = snapshot(shop)
    with pytest.raises(ValueError):
        shop.place('O1', 'PEN', 1, 100)   # otherwise valid order
    assert snapshot(shop) == before


@pytest.mark.req('OR-5', 'OR-6')
def test_insufficient_stock_on_empty_initial_inventory():
    shop = Bookstore({'X': 0})
    with pytest.raises(ValueError):
        shop.place('O1', 'X', 1, 100)
    assert shop.stock == {'X': 0} and shop.orders == {}


# --- LC-2 / LC-3: valid transitions ---------------------------------------------

@pytest.mark.req('LC-1', 'LC-2')
def test_ship_placed_order(placed):
    placed.ship('O1')
    assert placed.orders['O1']['status'] == 'SHIPPED'
    assert placed.stock['BOOK'] == 8            # stock unchanged by shipping
    assert placed.orders['O1']['total'] == 3000


@pytest.mark.req('LC-1', 'LC-3')
def test_cancel_placed_order_restores_stock(placed):
    placed.cancel('O1')
    assert placed.orders['O1']['status'] == 'CANCELLED'
    assert placed.stock['BOOK'] == INITIAL_STOCK['BOOK']


@pytest.mark.req('LC-3')
def test_cancel_restores_only_that_orders_quantity(shop):
    shop.place('O1', 'BOOK', 2, 1000)
    shop.place('O2', 'BOOK', 5, 1000)
    shop.cancel('O2')
    assert shop.stock['BOOK'] == 8
    assert shop.orders['O1']['status'] == 'PLACED'


@pytest.mark.req('LC-3', 'OR-5')
def test_restored_stock_can_be_ordered_again(shop):
    shop.place('O1', 'PEN', 3, 100)
    shop.cancel('O1')
    shop.place('O2', 'PEN', 3, 100)     # exactly the restored stock
    assert shop.stock['PEN'] == 0


# --- LC-4: invalid transitions from terminal states ----------------------------

@pytest.mark.req('LC-1', 'LC-4')
@pytest.mark.parametrize('state_fixture, action, status', [
    ('shipped', 'ship', 'SHIPPED'),
    ('shipped', 'cancel', 'SHIPPED'),
    ('cancelled', 'ship', 'CANCELLED'),
    ('cancelled', 'cancel', 'CANCELLED'),
])
def test_invalid_transition_raises_and_changes_nothing(request, state_fixture, action, status):
    shop = request.getfixturevalue(state_fixture)
    before = snapshot(shop)
    with pytest.raises(ValueError):
        getattr(shop, action)('O1')
    assert shop.orders['O1']['status'] == status
    assert snapshot(shop) == before


@pytest.mark.req('LC-3', 'LC-4')
def test_stock_restored_exactly_once_on_repeated_cancel(placed):
    placed.cancel('O1')
    with pytest.raises(ValueError):
        placed.cancel('O1')
    assert placed.stock['BOOK'] == INITIAL_STOCK['BOOK']


@pytest.mark.req('LC-2', 'LC-4')
def test_cancelling_shipped_order_does_not_restore_stock(shipped):
    with pytest.raises(ValueError):
        shipped.cancel('O1')
    assert shipped.stock['BOOK'] == 8


# --- LC-5: unknown order IDs ----------------------------------------------------

@pytest.mark.req('LC-5')
@pytest.mark.parametrize('action', ['ship', 'cancel'])
def test_unknown_order_id_raises_key_error(placed, action):
    before = snapshot(placed)
    with pytest.raises(KeyError):
        getattr(placed, action)('NOPE')
    assert snapshot(placed) == before


@pytest.mark.req('LC-5')
@pytest.mark.parametrize('action', ['ship', 'cancel'])
def test_unknown_order_id_on_empty_shop(shop, action):
    with pytest.raises(KeyError):
        getattr(shop, action)('O1')


@pytest.mark.req('PR-0', 'OR-7')
def test_stored_order_total_is_integer_cents(shop):
    shop.place('O1', 'BOOK', 3, 333, coupon=True)   # 5% of 999 = 49.95 -> 49
    assert shop.orders['O1']['total'] == 999 - 49 + 1000
    assert type(shop.orders['O1']['total']) is int
