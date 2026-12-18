"""Pricing tests derived from the Phase A designs (docs/test_design.md).

Requirement IDs (docs/traceability.md):
  PR-0 monetary values are integer cents
  PR-1 negative subtotal -> ValueError; zero is valid
  PR-2 premium: 15% if subtotal >= 10,000 else 10%
  PR-3 non-premium: 5% with coupon else 0%; premium and coupon do not stack
  PR-4 shipping free if subtotal >= 15,000
  PR-5 below 15,000: premium 500, non-premium express 1,500, other 1,000
  PR-6 total = subtotal - floor(discount) + shipping; shipping uses original subtotal
"""
import itertools

import pytest

from bookstore.pricing import discount_rate, order_total, shipping_fee


FLAGS = list(itertools.product([False, True], repeat=2))


# --- PR-1: negative and zero subtotals (EP: invalid partition / boundary) ----

@pytest.mark.req('PR-1')
@pytest.mark.parametrize('subtotal', [-1, -10000])
@pytest.mark.parametrize('premium, coupon', FLAGS)
def test_discount_rate_rejects_negative_subtotal(subtotal, premium, coupon):
    with pytest.raises(ValueError):
        discount_rate(subtotal, premium, coupon)


@pytest.mark.req('PR-1')
@pytest.mark.parametrize('subtotal', [-1, -20000])
@pytest.mark.parametrize('premium, express', FLAGS)
def test_shipping_fee_rejects_negative_subtotal(subtotal, premium, express):
    with pytest.raises(ValueError):
        shipping_fee(subtotal, premium, express)


@pytest.mark.req('PR-1', 'PR-6')
@pytest.mark.parametrize('premium, coupon, express',
                         list(itertools.product([False, True], repeat=3)))
def test_order_total_rejects_negative_subtotal(premium, coupon, express):
    with pytest.raises(ValueError):
        order_total(-1, premium, coupon, express)


@pytest.mark.req('PR-1', 'PR-2', 'PR-3')
@pytest.mark.parametrize('premium, coupon, expected', [
    (False, False, 0),
    (False, True, 5),
    (True, False, 10),
    (True, True, 10),
])
def test_discount_rate_accepts_zero_subtotal(premium, coupon, expected):
    assert discount_rate(0, premium, coupon) == expected


@pytest.mark.req('PR-1', 'PR-5')
@pytest.mark.parametrize('premium, express, expected', [
    (False, False, 1000),
    (False, True, 1500),
    (True, False, 500),
    (True, True, 500),
])
def test_shipping_fee_accepts_zero_subtotal(premium, express, expected):
    assert shipping_fee(0, premium, express) == expected


# --- PR-2 / PR-3: complete discount decision table (8 rules) -----------------
# subtotal >= 10,000 represented by 12,000; < 10,000 represented by 5,000.

@pytest.mark.req('PR-2', 'PR-3')
@pytest.mark.parametrize('rule, subtotal, premium, coupon, expected', [
    ('D1', 12000, True, True, 15),
    ('D2', 12000, True, False, 15),
    ('D3', 12000, False, True, 5),
    ('D4', 12000, False, False, 0),
    ('D5', 5000, True, True, 10),
    ('D6', 5000, True, False, 10),
    ('D7', 5000, False, True, 5),
    ('D8', 5000, False, False, 0),
])
def test_discount_decision_table(rule, subtotal, premium, coupon, expected):
    assert discount_rate(subtotal, premium, coupon) == expected, rule


# --- PR-2 / PR-3: boundary values around the 10,000 threshold ----------------

@pytest.mark.req('PR-2')
@pytest.mark.parametrize('subtotal, expected', [
    (9999, 10),
    (10000, 15),   # "at least 10,000" -> boundary belongs to the 15% partition
    (10001, 15),
])
def test_premium_discount_threshold_boundaries(subtotal, expected):
    assert discount_rate(subtotal, True, False) == expected


@pytest.mark.req('PR-3')
@pytest.mark.parametrize('subtotal', [9999, 10000, 10001])
def test_non_premium_discount_ignores_threshold(subtotal):
    assert discount_rate(subtotal, False, True) == 5
    assert discount_rate(subtotal, False, False) == 0


@pytest.mark.req('PR-3')
@pytest.mark.parametrize('subtotal, expected', [(5000, 10), (10000, 15), (20000, 15)])
def test_premium_and_coupon_do_not_stack(subtotal, expected):
    assert discount_rate(subtotal, True, True) == expected
    assert discount_rate(subtotal, True, True) == discount_rate(subtotal, True, False)


# --- PR-4 / PR-5: complete shipping decision table (8 rules) -----------------
# subtotal >= 15,000 represented by 20,000; < 15,000 represented by 5,000.

@pytest.mark.req('PR-4', 'PR-5')
@pytest.mark.parametrize('rule, subtotal, premium, express, expected', [
    ('S1', 20000, True, True, 0),
    ('S2', 20000, True, False, 0),
    ('S3', 20000, False, True, 0),
    ('S4', 20000, False, False, 0),
    ('S5', 5000, True, True, 500),
    ('S6', 5000, True, False, 500),
    ('S7', 5000, False, True, 1500),
    ('S8', 5000, False, False, 1000),
])
def test_shipping_decision_table(rule, subtotal, premium, express, expected):
    assert shipping_fee(subtotal, premium, express) == expected, rule


# --- PR-4 / PR-5: boundary values around the 15,000 threshold ----------------

@pytest.mark.req('PR-4', 'PR-5')
@pytest.mark.parametrize('premium, express, below_fee', [
    (False, False, 1000),
    (False, True, 1500),
    (True, False, 500),
    (True, True, 500),
])
@pytest.mark.parametrize('subtotal, free', [(14999, False), (15000, True), (15001, True)])
def test_shipping_threshold_boundaries(subtotal, free, premium, express, below_fee):
    expected = 0 if free else below_fee
    assert shipping_fee(subtotal, premium, express) == expected


# --- PR-6: order total --------------------------------------------------------

@pytest.mark.req('PR-6', 'PR-2', 'PR-3', 'PR-4', 'PR-5')
@pytest.mark.parametrize('subtotal, premium, coupon, express, expected', [
    (0, False, False, False, 1000),
    (0, True, False, False, 500),
    (5000, False, False, False, 6000),
    (5000, False, True, False, 5750),
    (5000, False, False, True, 6500),
    (5000, True, True, True, 5000),
    (9999, True, False, False, 9500),     # 10% of 9,999 = 999.9 -> 999
    (10000, True, False, False, 9000),    # 15% boundary
    (10001, True, False, False, 9001),    # 1,500.15 -> 1,500
    (14999, False, True, True, 15750),    # 749.95 -> 749, express fee
    (15000, False, False, False, 15000),  # free-shipping boundary
    (20000, True, True, True, 17000),
], ids=lambda v: str(v))
def test_order_total_examples(subtotal, premium, coupon, express, expected):
    assert order_total(subtotal, premium, coupon, express) == expected


@pytest.mark.req('PR-6')
@pytest.mark.parametrize('subtotal, premium, coupon, expected', [
    (999, False, True, 999 - 49 + 1000),     # 49.95 -> 49
    (19, False, True, 19 - 0 + 1000),        # 0.95 -> 0
    (10003, True, False, 10003 - 1500 + 500),  # 1,500.45 -> 1,500
    (9995, True, True, 9995 - 999 + 500),    # 999.5 -> 999 (not rounded half-up)
])
def test_discount_amount_is_rounded_down(subtotal, premium, coupon, expected):
    assert order_total(subtotal, premium, coupon, False) == expected


@pytest.mark.req('PR-6', 'PR-4')
@pytest.mark.parametrize('premium, coupon, expected', [
    (True, False, 15000 - 2250),   # discounted 12,750 is below 15,000 ...
    (False, True, 15000 - 750),    # ... but shipping stays free
])
def test_shipping_uses_original_subtotal(premium, coupon, expected):
    assert order_total(15000, premium, coupon, False) == expected


@pytest.mark.req('PR-6', 'PR-5')
def test_shipping_charged_just_below_threshold_after_discount():
    # 14,999 is below the threshold, so shipping is charged (15% = 2,249.85 -> 2,249).
    assert order_total(14999, True, False, False) == 14999 - 2249 + 500


# --- PR-0: monetary values are integer cents (added after mutation round 1) --
# Mutant M15 (`// 100` -> `// 100.0`) survived round 1: it yields 1950.0, which
# compares equal to 1950, so value assertions alone cannot detect it.

@pytest.mark.req('PR-0', 'PR-6')
@pytest.mark.parametrize('subtotal, premium, coupon, express', [
    (0, False, False, False),
    (999, False, True, False),
    (10001, True, False, False),
    (15000, True, True, True),
])
def test_order_total_is_integer_cents(subtotal, premium, coupon, express):
    total = order_total(subtotal, premium, coupon, express)
    assert type(total) is int
