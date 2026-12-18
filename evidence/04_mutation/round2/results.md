# Mutation results: round2

| ID | File:line | Original | Mutated | Operator | Starter | Expanded | # killing tests (expanded) |
|---|---|---|---|---|---|---|---|
| M01 | pricing.py:2 | `if subtotal < 0:` | `if subtotal <= 0:` | ROR | survived | killed | 7 |
| M02 | pricing.py:4 | `if premium and subtotal >= 10000:` | `if premium and subtotal > 10000:` | ROR | survived | killed | 5 |
| M03 | pricing.py:4 | `if premium and subtotal >= 10000:` | `if premium or subtotal >= 10000:` | LCR (Boolean) | survived | killed | 17 |
| M04 | pricing.py:4 | `if premium and subtotal >= 10000:` | `if premium and subtotal >= 1000:` | CRP | survived | killed | 7 |
| M05 | pricing.py:5 | `return 15` | `return 10` | CRP | survived | killed | 14 |
| M06 | pricing.py:7 | `return 10` | `return 15` | CRP | survived | killed | 9 |
| M07 | pricing.py:8 | `if coupon:` | `if not coupon:` | Boolean negation | survived | killed | 21 |
| M08 | pricing.py:9 | `return 5` | `return 0` | CRP | survived | killed | 12 |
| M09 | pricing.py:14 | `if subtotal < 0:` | `if subtotal < -1:` | CRP | survived | killed | 4 |
| M10 | pricing.py:16 | `if subtotal >= 15000:` | `if subtotal > 15000:` | ROR | survived | killed | 8 |
| M11 | pricing.py:18 | `if premium:` | `if not premium:` | Boolean negation | killed | killed | 35 |
| M12 | pricing.py:19 | `return 500` | `return 1000` | CRP | survived | killed | 16 |
| M13 | pricing.py:21 | `return 1500` | `return 1000` | CRP | survived | killed | 6 |
| M14 | pricing.py:26 | `discount = subtotal * discount_rate(subtotal, premium, coupon) // 100` | `discount = subtotal * discount_rate(subtotal, premium, coupon) / 100` | AOR | survived | killed | 13 |
| M15 | pricing.py:26 | `discount = subtotal * discount_rate(subtotal, premium, coupon) // 100` | `discount = subtotal * discount_rate(subtotal, premium, coupon) // 100.0` | CRP (int -> float literal) | survived | killed | 5 |
| M16 | pricing.py:27 | `return subtotal - discount + shipping_fee(subtotal, premium, express)` | `return subtotal + discount + shipping_fee(subtotal, premium, express)` | AOR | survived | killed | 17 |
| M17 | pricing.py:27 | `return subtotal - discount + shipping_fee(subtotal, premium, express)` | `return subtotal - discount - shipping_fee(subtotal, premium, express)` | AOR | survived | killed | 22 |
| M18 | orders.py:8 | `def place(self, order_id, sku, quantity, unit_price, premium=False,` | `def place(self, order_id, sku, quantity, unit_price, premium=True,` | CRP (default) | survived | killed | 6 |
| M19 | orders.py:9 | `coupon=False, express=False):` | `coupon=True, express=False):` | CRP (default) | survived | killed | 3 |
| M20 | orders.py:9 | `coupon=False, express=False):` | `coupon=False, express=True):` | CRP (default) | survived | killed | 4 |
| M21 | orders.py:10 | `if order_id in self.orders:` | `if order_id not in self.orders:` | ROR (membership) | killed | killed | 39 |
| M22 | orders.py:12 | `if sku not in self.stock or quantity <= 0 or unit_price <= 0:` | `if sku not in self.stock or quantity < 0 or unit_price <= 0:` | ROR | survived | killed | 2 |
| M23 | orders.py:12 | `if sku not in self.stock or quantity <= 0 or unit_price <= 0:` | `if sku not in self.stock or quantity <= 0 or unit_price < 0:` | ROR | survived | killed | 2 |
| M24 | orders.py:12 | `if sku not in self.stock or quantity <= 0 or unit_price <= 0:` | `if sku not in self.stock and quantity <= 0 or unit_price <= 0:` | LCR (Boolean) | survived | killed | 6 |
| M25 | orders.py:14 | `if quantity > self.stock[sku]:` | `if quantity >= self.stock[sku]:` | ROR | survived | killed | 5 |
| M26 | orders.py:17 | `self.stock[sku] -= quantity` | `self.stock[sku] += quantity` | AOR | killed | killed | 15 |
| M27 | orders.py:24 | `if order['status'] != 'PLACED':` | `if order['status'] == 'PLACED':` | ROR | survived | killed | 6 |
| M28 | orders.py:26 | `order['status'] = 'SHIPPED'` | `order['status'] = 'PLACED'` | CRP | survived | killed | 4 |
| M29 | orders.py:30 | `if order['status'] != 'PLACED':` | `if order['status'] != 'SHIPPED':` | CRP | survived | killed | 9 |
| M30 | orders.py:32 | `self.stock[order['sku']] += order['quantity']` | `self.stock[order['sku']] -= order['quantity']` | AOR | survived | killed | 4 |
| M31 | orders.py:33 | `order['status'] = 'CANCELLED'` | `order['status'] = 'PLACED'` | CRP | survived | killed | 4 |
| M32 | orders.py:12 | `if sku not in self.stock or quantity <= 0 or unit_price <= 0:` | `if sku not in self.stock or quantity < 1 or unit_price <= 0:` | ROR+CRP (boundary rewrite) | equivalent | equivalent | 0 |
| M33 | pricing.py:4 | `if premium and subtotal >= 10000:` | `if premium and subtotal > 9999:` | ROR+CRP (boundary rewrite) | equivalent | equivalent | 0 |

## Scores

- **starter**: killed 3, survived (non-equivalent) 28, equivalent 2, invalid 0, timeout 0 -> mutation score = 3/(3+28) = 9.68%
- **expanded**: killed 31, survived (non-equivalent) 0, equivalent 2, invalid 0, timeout 0 -> mutation score = 31/(31+0) = 100.00%

## Killing tests per mutant

### M01
- starter: (none)
- expanded: test_pricing::test_discount_rate_accepts_zero_subtotal[False-False-0] | test_pricing::test_discount_rate_accepts_zero_subtotal[False-True-5] | test_pricing::test_discount_rate_accepts_zero_subtotal[True-False-10] | test_pricing::test_discount_rate_accepts_zero_subtotal[True-True-10] | test_pricing::test_order_total_examples[0-False-False-False-1000] | test_pricing::test_order_total_examples[0-True-False-False-500] | test_pricing::test_order_total_is_integer_cents[0-False-False-False]

### M02
- starter: (none)
- expanded: test_orders::test_stored_total_matches_pricing_rules[5-2000-flags2-9000] | test_orders::test_stored_total_matches_pricing_rules[4-2500-flags4-9000] | test_pricing::test_premium_discount_threshold_boundaries[10000-15] | test_pricing::test_premium_and_coupon_do_not_stack[10000-15] | test_pricing::test_order_total_examples[10000-True-False-False-9000]

### M03
- starter: (none)
- expanded: test_orders::test_stored_total_matches_pricing_rules[10-1500-flags3-15000] | test_pricing::test_discount_rate_accepts_zero_subtotal[True-False-10] | test_pricing::test_discount_rate_accepts_zero_subtotal[True-True-10] | test_pricing::test_discount_decision_table[D3-12000-False-True-5] | test_pricing::test_discount_decision_table[D4-12000-False-False-0] | test_pricing::test_discount_decision_table[D5-5000-True-True-10] | test_pricing::test_discount_decision_table[D6-5000-True-False-10] | test_pricing::test_premium_discount_threshold_boundaries[9999-10] | test_pricing::test_non_premium_discount_ignores_threshold[10000] | test_pricing::test_non_premium_discount_ignores_threshold[10001] | test_pricing::test_premium_and_coupon_do_not_stack[5000-10] | test_pricing::test_order_total_examples[5000-True-True-True-5000] | test_pricing::test_order_total_examples[9999-True-False-False-9500] | test_pricing::test_order_total_examples[14999-False-True-True-15750] | test_pricing::test_order_total_examples[15000-False-False-False-15000] | test_pricing::test_discount_amount_is_rounded_down[9995-True-True-9496] | test_pricing::test_shipping_uses_original_subtotal[False-True-14250]

### M04
- starter: (none)
- expanded: test_pricing::test_discount_decision_table[D5-5000-True-True-10] | test_pricing::test_discount_decision_table[D6-5000-True-False-10] | test_pricing::test_premium_discount_threshold_boundaries[9999-10] | test_pricing::test_premium_and_coupon_do_not_stack[5000-10] | test_pricing::test_order_total_examples[5000-True-True-True-5000] | test_pricing::test_order_total_examples[9999-True-False-False-9500] | test_pricing::test_discount_amount_is_rounded_down[9995-True-True-9496]

### M05
- starter: (none)
- expanded: test_orders::test_stored_total_matches_pricing_rules[5-2000-flags2-9000] | test_orders::test_stored_total_matches_pricing_rules[4-2500-flags4-9000] | test_pricing::test_discount_decision_table[D1-12000-True-True-15] | test_pricing::test_discount_decision_table[D2-12000-True-False-15] | test_pricing::test_premium_discount_threshold_boundaries[10000-15] | test_pricing::test_premium_discount_threshold_boundaries[10001-15] | test_pricing::test_premium_and_coupon_do_not_stack[10000-15] | test_pricing::test_premium_and_coupon_do_not_stack[20000-15] | test_pricing::test_order_total_examples[10000-True-False-False-9000] | test_pricing::test_order_total_examples[10001-True-False-False-9001] | test_pricing::test_order_total_examples[20000-True-True-True-17000] | test_pricing::test_discount_amount_is_rounded_down[10003-True-False-9003] | test_pricing::test_shipping_uses_original_subtotal[True-False-12750] | test_pricing::test_shipping_charged_just_below_threshold_after_discount

### M06
- starter: (none)
- expanded: test_pricing::test_discount_rate_accepts_zero_subtotal[True-False-10] | test_pricing::test_discount_rate_accepts_zero_subtotal[True-True-10] | test_pricing::test_discount_decision_table[D5-5000-True-True-10] | test_pricing::test_discount_decision_table[D6-5000-True-False-10] | test_pricing::test_premium_discount_threshold_boundaries[9999-10] | test_pricing::test_premium_and_coupon_do_not_stack[5000-10] | test_pricing::test_order_total_examples[5000-True-True-True-5000] | test_pricing::test_order_total_examples[9999-True-False-False-9500] | test_pricing::test_discount_amount_is_rounded_down[9995-True-True-9496]

### M07
- starter: (none)
- expanded: test_orders::test_successful_order_records_placed_order | test_orders::test_stored_total_matches_pricing_rules[3-1000-flags1-4350] | test_orders::test_stored_total_matches_pricing_rules[10-1500-flags3-15000] | test_orders::test_ship_placed_order | test_orders::test_stored_order_total_is_integer_cents | test_pricing::test_discount_rate_accepts_zero_subtotal[False-False-0] | test_pricing::test_discount_rate_accepts_zero_subtotal[False-True-5] | test_pricing::test_discount_decision_table[D3-12000-False-True-5] | test_pricing::test_discount_decision_table[D4-12000-False-False-0] | test_pricing::test_discount_decision_table[D7-5000-False-True-5] | test_pricing::test_discount_decision_table[D8-5000-False-False-0] | test_pricing::test_non_premium_discount_ignores_threshold[9999] | test_pricing::test_non_premium_discount_ignores_threshold[10000] | test_pricing::test_non_premium_discount_ignores_threshold[10001] | test_pricing::test_order_total_examples[5000-False-False-False-6000] | test_pricing::test_order_total_examples[5000-False-True-False-5750] | test_pricing::test_order_total_examples[5000-False-False-True-6500] | test_pricing::test_order_total_examples[14999-False-True-True-15750] | test_pricing::test_order_total_examples[15000-False-False-False-15000] | test_pricing::test_discount_amount_is_rounded_down[999-False-True-1950] | test_pricing::test_shipping_uses_original_subtotal[False-True-14250]

### M08
- starter: (none)
- expanded: test_orders::test_stored_total_matches_pricing_rules[3-1000-flags1-4350] | test_orders::test_stored_order_total_is_integer_cents | test_pricing::test_discount_rate_accepts_zero_subtotal[False-True-5] | test_pricing::test_discount_decision_table[D3-12000-False-True-5] | test_pricing::test_discount_decision_table[D7-5000-False-True-5] | test_pricing::test_non_premium_discount_ignores_threshold[9999] | test_pricing::test_non_premium_discount_ignores_threshold[10000] | test_pricing::test_non_premium_discount_ignores_threshold[10001] | test_pricing::test_order_total_examples[5000-False-True-False-5750] | test_pricing::test_order_total_examples[14999-False-True-True-15750] | test_pricing::test_discount_amount_is_rounded_down[999-False-True-1950] | test_pricing::test_shipping_uses_original_subtotal[False-True-14250]

### M09
- starter: (none)
- expanded: test_pricing::test_shipping_fee_rejects_negative_subtotal[False-False--1] | test_pricing::test_shipping_fee_rejects_negative_subtotal[False-True--1] | test_pricing::test_shipping_fee_rejects_negative_subtotal[True-False--1] | test_pricing::test_shipping_fee_rejects_negative_subtotal[True-True--1]

### M10
- starter: (none)
- expanded: test_orders::test_stored_total_matches_pricing_rules[10-1500-flags3-15000] | test_pricing::test_shipping_threshold_boundaries[15000-True-False-False-1000] | test_pricing::test_shipping_threshold_boundaries[15000-True-False-True-1500] | test_pricing::test_shipping_threshold_boundaries[15000-True-True-False-500] | test_pricing::test_shipping_threshold_boundaries[15000-True-True-True-500] | test_pricing::test_order_total_examples[15000-False-False-False-15000] | test_pricing::test_shipping_uses_original_subtotal[True-False-12750] | test_pricing::test_shipping_uses_original_subtotal[False-True-14250]

### M11
- starter: test_starter::test_standard_shipping
- expanded: test_orders::test_successful_order_records_placed_order | test_orders::test_stored_total_matches_pricing_rules[1-1-flags0-1001] | test_orders::test_stored_total_matches_pricing_rules[3-1000-flags1-4350] | test_orders::test_stored_total_matches_pricing_rules[5-2000-flags2-9000] | test_orders::test_stored_total_matches_pricing_rules[4-2500-flags4-9000] | test_orders::test_ship_placed_order | test_orders::test_stored_order_total_is_integer_cents | test_pricing::test_shipping_fee_accepts_zero_subtotal[False-False-1000] | test_pricing::test_shipping_fee_accepts_zero_subtotal[False-True-1500] | test_pricing::test_shipping_fee_accepts_zero_subtotal[True-False-500] | test_pricing::test_shipping_fee_accepts_zero_subtotal[True-True-500] | test_pricing::test_shipping_decision_table[S5-5000-True-True-500] | test_pricing::test_shipping_decision_table[S6-5000-True-False-500] | test_pricing::test_shipping_decision_table[S7-5000-False-True-1500] | test_pricing::test_shipping_decision_table[S8-5000-False-False-1000] | test_pricing::test_shipping_threshold_boundaries[14999-False-False-False-1000] | test_pricing::test_shipping_threshold_boundaries[14999-False-False-True-1500] | test_pricing::test_shipping_threshold_boundaries[14999-False-True-False-500] | test_pricing::test_shipping_threshold_boundaries[14999-False-True-True-500] | test_pricing::test_order_total_examples[0-False-False-False-1000] | test_pricing::test_order_total_examples[0-True-False-False-500] | test_pricing::test_order_total_examples[5000-False-False-False-6000] | test_pricing::test_order_total_examples[5000-False-True-False-5750] | test_pricing::test_order_total_examples[5000-False-False-True-6500] | test_pricing::test_order_total_examples[5000-True-True-True-5000] | test_pricing::test_order_total_examples[9999-True-False-False-9500] | test_pricing::test_order_total_examples[10000-True-False-False-9000] | test_pricing::test_order_total_examples[10001-True-False-False-9001] | test_pricing::test_order_total_examples[14999-False-True-True-15750] | test_pricing::test_discount_amount_is_rounded_down[999-False-True-1950] | test_pricing::test_discount_amount_is_rounded_down[19-False-True-1019] | test_pricing::test_discount_amount_is_rounded_down[10003-True-False-9003] | test_pricing::test_discount_amount_is_rounded_down[9995-True-True-9496] | test_pricing::test_shipping_charged_just_below_threshold_after_discount | test_starter::test_standard_shipping

### M12
- starter: (none)
- expanded: test_orders::test_stored_total_matches_pricing_rules[5-2000-flags2-9000] | test_orders::test_stored_total_matches_pricing_rules[4-2500-flags4-9000] | test_pricing::test_shipping_fee_accepts_zero_subtotal[True-False-500] | test_pricing::test_shipping_fee_accepts_zero_subtotal[True-True-500] | test_pricing::test_shipping_decision_table[S5-5000-True-True-500] | test_pricing::test_shipping_decision_table[S6-5000-True-False-500] | test_pricing::test_shipping_threshold_boundaries[14999-False-True-False-500] | test_pricing::test_shipping_threshold_boundaries[14999-False-True-True-500] | test_pricing::test_order_total_examples[0-True-False-False-500] | test_pricing::test_order_total_examples[5000-True-True-True-5000] | test_pricing::test_order_total_examples[9999-True-False-False-9500] | test_pricing::test_order_total_examples[10000-True-False-False-9000] | test_pricing::test_order_total_examples[10001-True-False-False-9001] | test_pricing::test_discount_amount_is_rounded_down[10003-True-False-9003] | test_pricing::test_discount_amount_is_rounded_down[9995-True-True-9496] | test_pricing::test_shipping_charged_just_below_threshold_after_discount

### M13
- starter: (none)
- expanded: test_orders::test_stored_total_matches_pricing_rules[3-1000-flags1-4350] | test_pricing::test_shipping_fee_accepts_zero_subtotal[False-True-1500] | test_pricing::test_shipping_decision_table[S7-5000-False-True-1500] | test_pricing::test_shipping_threshold_boundaries[14999-False-False-True-1500] | test_pricing::test_order_total_examples[5000-False-False-True-6500] | test_pricing::test_order_total_examples[14999-False-True-True-15750]

### M14
- starter: (none)
- expanded: test_orders::test_stored_order_total_is_integer_cents | test_pricing::test_order_total_examples[9999-True-False-False-9500] | test_pricing::test_order_total_examples[10001-True-False-False-9001] | test_pricing::test_order_total_examples[14999-False-True-True-15750] | test_pricing::test_discount_amount_is_rounded_down[999-False-True-1950] | test_pricing::test_discount_amount_is_rounded_down[19-False-True-1019] | test_pricing::test_discount_amount_is_rounded_down[10003-True-False-9003] | test_pricing::test_discount_amount_is_rounded_down[9995-True-True-9496] | test_pricing::test_shipping_charged_just_below_threshold_after_discount | test_pricing::test_order_total_is_integer_cents[0-False-False-False] | test_pricing::test_order_total_is_integer_cents[999-False-True-False] | test_pricing::test_order_total_is_integer_cents[10001-True-False-False] | test_pricing::test_order_total_is_integer_cents[15000-True-True-True]

### M15
- starter: (none)
- expanded: test_orders::test_stored_order_total_is_integer_cents | test_pricing::test_order_total_is_integer_cents[0-False-False-False] | test_pricing::test_order_total_is_integer_cents[999-False-True-False] | test_pricing::test_order_total_is_integer_cents[10001-True-False-False] | test_pricing::test_order_total_is_integer_cents[15000-True-True-True]

### M16
- starter: (none)
- expanded: test_orders::test_stored_total_matches_pricing_rules[3-1000-flags1-4350] | test_orders::test_stored_total_matches_pricing_rules[5-2000-flags2-9000] | test_orders::test_stored_total_matches_pricing_rules[4-2500-flags4-9000] | test_orders::test_stored_order_total_is_integer_cents | test_pricing::test_order_total_examples[5000-False-True-False-5750] | test_pricing::test_order_total_examples[5000-True-True-True-5000] | test_pricing::test_order_total_examples[9999-True-False-False-9500] | test_pricing::test_order_total_examples[10000-True-False-False-9000] | test_pricing::test_order_total_examples[10001-True-False-False-9001] | test_pricing::test_order_total_examples[14999-False-True-True-15750] | test_pricing::test_order_total_examples[20000-True-True-True-17000] | test_pricing::test_discount_amount_is_rounded_down[999-False-True-1950] | test_pricing::test_discount_amount_is_rounded_down[10003-True-False-9003] | test_pricing::test_discount_amount_is_rounded_down[9995-True-True-9496] | test_pricing::test_shipping_uses_original_subtotal[True-False-12750] | test_pricing::test_shipping_uses_original_subtotal[False-True-14250] | test_pricing::test_shipping_charged_just_below_threshold_after_discount

### M17
- starter: (none)
- expanded: test_orders::test_successful_order_records_placed_order | test_orders::test_stored_total_matches_pricing_rules[1-1-flags0-1001] | test_orders::test_stored_total_matches_pricing_rules[3-1000-flags1-4350] | test_orders::test_stored_total_matches_pricing_rules[5-2000-flags2-9000] | test_orders::test_stored_total_matches_pricing_rules[4-2500-flags4-9000] | test_orders::test_ship_placed_order | test_orders::test_stored_order_total_is_integer_cents | test_pricing::test_order_total_examples[0-False-False-False-1000] | test_pricing::test_order_total_examples[0-True-False-False-500] | test_pricing::test_order_total_examples[5000-False-False-False-6000] | test_pricing::test_order_total_examples[5000-False-True-False-5750] | test_pricing::test_order_total_examples[5000-False-False-True-6500] | test_pricing::test_order_total_examples[5000-True-True-True-5000] | test_pricing::test_order_total_examples[9999-True-False-False-9500] | test_pricing::test_order_total_examples[10000-True-False-False-9000] | test_pricing::test_order_total_examples[10001-True-False-False-9001] | test_pricing::test_order_total_examples[14999-False-True-True-15750] | test_pricing::test_discount_amount_is_rounded_down[999-False-True-1950] | test_pricing::test_discount_amount_is_rounded_down[19-False-True-1019] | test_pricing::test_discount_amount_is_rounded_down[10003-True-False-9003] | test_pricing::test_discount_amount_is_rounded_down[9995-True-True-9496] | test_pricing::test_shipping_charged_just_below_threshold_after_discount

### M18
- starter: (none)
- expanded: test_orders::test_successful_order_records_placed_order | test_orders::test_stored_total_matches_pricing_rules[1-1-flags0-1001] | test_orders::test_stored_total_matches_pricing_rules[3-1000-flags1-4350] | test_orders::test_stored_total_matches_pricing_rules[10-1500-flags3-15000] | test_orders::test_ship_placed_order | test_orders::test_stored_order_total_is_integer_cents

### M19
- starter: (none)
- expanded: test_orders::test_successful_order_records_placed_order | test_orders::test_stored_total_matches_pricing_rules[10-1500-flags3-15000] | test_orders::test_ship_placed_order

### M20
- starter: (none)
- expanded: test_orders::test_successful_order_records_placed_order | test_orders::test_stored_total_matches_pricing_rules[1-1-flags0-1001] | test_orders::test_ship_placed_order | test_orders::test_stored_order_total_is_integer_cents

### M21
- starter: test_starter::test_order_reduces_stock
- expanded: test_orders::test_successful_order_records_placed_order | test_orders::test_successful_order_leaves_other_skus_untouched | test_orders::test_stored_total_matches_pricing_rules[1-1-flags0-1001] | test_orders::test_stored_total_matches_pricing_rules[3-1000-flags1-4350] | test_orders::test_stored_total_matches_pricing_rules[5-2000-flags2-9000] | test_orders::test_stored_total_matches_pricing_rules[10-1500-flags3-15000] | test_orders::test_stored_total_matches_pricing_rules[4-2500-flags4-9000] | test_orders::test_consecutive_orders_accumulate_stock_reduction | test_orders::test_quantity_up_to_available_stock_is_accepted[BOOK-9] | test_orders::test_quantity_up_to_available_stock_is_accepted[BOOK-10] | test_orders::test_quantity_up_to_available_stock_is_accepted[PEN-3] | test_orders::test_quantity_up_to_available_stock_is_accepted[PEN-1] | test_orders::test_ordering_exact_stock_empties_it_and_blocks_further_orders | test_orders::test_invalid_order_after_valid_one_keeps_existing_state[OR-2 unknown SKU] | test_orders::test_invalid_order_after_valid_one_keeps_existing_state[OR-2 SKU is case sensitive] | test_orders::test_invalid_order_after_valid_one_keeps_existing_state[OR-3 quantity 0] | test_orders::test_invalid_order_after_valid_one_keeps_existing_state[OR-3 quantity -1] | test_orders::test_invalid_order_after_valid_one_keeps_existing_state[OR-4 unit price 0] | test_orders::test_invalid_order_after_valid_one_keeps_existing_state[OR-4 unit price -1] | test_orders::test_invalid_order_after_valid_one_keeps_existing_state[OR-5 stock+1] | test_orders::test_invalid_order_after_valid_one_keeps_existing_state[OR-5 PEN stock+1] | test_orders::test_invalid_order_after_valid_one_keeps_existing_state[OR-5 zero stock] | test_orders::test_duplicate_order_id_rejected_in_every_state[placed] | test_orders::test_duplicate_order_id_rejected_in_every_state[shipped] | test_orders::test_duplicate_order_id_rejected_in_every_state[cancelled] | test_orders::test_ship_placed_order | test_orders::test_cancel_placed_order_restores_stock | test_orders::test_cancel_restores_only_that_orders_quantity | test_orders::test_restored_stock_can_be_ordered_again | test_orders::test_invalid_transition_raises_and_changes_nothing[shipped-ship-SHIPPED] | test_orders::test_invalid_transition_raises_and_changes_nothing[shipped-cancel-SHIPPED] | test_orders::test_invalid_transition_raises_and_changes_nothing[cancelled-ship-CANCELLED] | test_orders::test_invalid_transition_raises_and_changes_nothing[cancelled-cancel-CANCELLED] | test_orders::test_stock_restored_exactly_once_on_repeated_cancel | test_orders::test_cancelling_shipped_order_does_not_restore_stock | test_orders::test_unknown_order_id_raises_key_error[ship] | test_orders::test_unknown_order_id_raises_key_error[cancel] | test_orders::test_stored_order_total_is_integer_cents | test_starter::test_order_reduces_stock

### M22
- starter: (none)
- expanded: test_orders::test_invalid_order_is_rejected_without_side_effects[OR-3 quantity 0] | test_orders::test_invalid_order_after_valid_one_keeps_existing_state[OR-3 quantity 0]

### M23
- starter: (none)
- expanded: test_orders::test_invalid_order_is_rejected_without_side_effects[OR-4 unit price 0] | test_orders::test_invalid_order_after_valid_one_keeps_existing_state[OR-4 unit price 0]

### M24
- starter: (none)
- expanded: test_orders::test_invalid_order_is_rejected_without_side_effects[OR-2 unknown SKU] | test_orders::test_invalid_order_is_rejected_without_side_effects[OR-2 SKU is case sensitive] | test_orders::test_invalid_order_is_rejected_without_side_effects[OR-3 quantity 0] | test_orders::test_invalid_order_after_valid_one_keeps_existing_state[OR-2 unknown SKU] | test_orders::test_invalid_order_after_valid_one_keeps_existing_state[OR-2 SKU is case sensitive] | test_orders::test_invalid_order_after_valid_one_keeps_existing_state[OR-3 quantity 0]

### M25
- starter: (none)
- expanded: test_orders::test_stored_total_matches_pricing_rules[10-1500-flags3-15000] | test_orders::test_quantity_up_to_available_stock_is_accepted[BOOK-10] | test_orders::test_quantity_up_to_available_stock_is_accepted[PEN-3] | test_orders::test_ordering_exact_stock_empties_it_and_blocks_further_orders | test_orders::test_restored_stock_can_be_ordered_again

### M26
- starter: test_starter::test_order_reduces_stock
- expanded: test_orders::test_successful_order_records_placed_order | test_orders::test_consecutive_orders_accumulate_stock_reduction | test_orders::test_quantity_up_to_available_stock_is_accepted[BOOK-9] | test_orders::test_quantity_up_to_available_stock_is_accepted[BOOK-10] | test_orders::test_quantity_up_to_available_stock_is_accepted[PEN-3] | test_orders::test_quantity_up_to_available_stock_is_accepted[PEN-1] | test_orders::test_ordering_exact_stock_empties_it_and_blocks_further_orders | test_orders::test_invalid_order_after_valid_one_keeps_existing_state[OR-5 stock+1] | test_orders::test_ship_placed_order | test_orders::test_cancel_placed_order_restores_stock | test_orders::test_cancel_restores_only_that_orders_quantity | test_orders::test_restored_stock_can_be_ordered_again | test_orders::test_stock_restored_exactly_once_on_repeated_cancel | test_orders::test_cancelling_shipped_order_does_not_restore_stock | test_starter::test_order_reduces_stock

### M27
- starter: (none)
- expanded: test_orders::test_duplicate_order_id_rejected_in_every_state[shipped] | test_orders::test_ship_placed_order | test_orders::test_invalid_transition_raises_and_changes_nothing[shipped-ship-SHIPPED] | test_orders::test_invalid_transition_raises_and_changes_nothing[shipped-cancel-SHIPPED] | test_orders::test_invalid_transition_raises_and_changes_nothing[cancelled-ship-CANCELLED] | test_orders::test_cancelling_shipped_order_does_not_restore_stock

### M28
- starter: (none)
- expanded: test_orders::test_ship_placed_order | test_orders::test_invalid_transition_raises_and_changes_nothing[shipped-ship-SHIPPED] | test_orders::test_invalid_transition_raises_and_changes_nothing[shipped-cancel-SHIPPED] | test_orders::test_cancelling_shipped_order_does_not_restore_stock

### M29
- starter: (none)
- expanded: test_orders::test_duplicate_order_id_rejected_in_every_state[cancelled] | test_orders::test_cancel_placed_order_restores_stock | test_orders::test_cancel_restores_only_that_orders_quantity | test_orders::test_restored_stock_can_be_ordered_again | test_orders::test_invalid_transition_raises_and_changes_nothing[shipped-cancel-SHIPPED] | test_orders::test_invalid_transition_raises_and_changes_nothing[cancelled-ship-CANCELLED] | test_orders::test_invalid_transition_raises_and_changes_nothing[cancelled-cancel-CANCELLED] | test_orders::test_stock_restored_exactly_once_on_repeated_cancel | test_orders::test_cancelling_shipped_order_does_not_restore_stock

### M30
- starter: (none)
- expanded: test_orders::test_cancel_placed_order_restores_stock | test_orders::test_cancel_restores_only_that_orders_quantity | test_orders::test_restored_stock_can_be_ordered_again | test_orders::test_stock_restored_exactly_once_on_repeated_cancel

### M31
- starter: (none)
- expanded: test_orders::test_cancel_placed_order_restores_stock | test_orders::test_invalid_transition_raises_and_changes_nothing[cancelled-ship-CANCELLED] | test_orders::test_invalid_transition_raises_and_changes_nothing[cancelled-cancel-CANCELLED] | test_orders::test_stock_restored_exactly_once_on_repeated_cancel

### M32
- starter: (none)
- expanded: (none)
- equivalence justification: quantity is an integer by assumption in the brief; for every integer q, q <= 0 <=> q < 1

### M33
- starter: (none)
- expanded: (none)
- equivalence justification: subtotal is integer cents by assumption in the brief; for every integer s, s >= 10000 <=> s > 9999
