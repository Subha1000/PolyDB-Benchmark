"""Shared, reproducible inputs and expected results for all workloads."""

from benchmarking.benchmark_inputs import (
    W1_CUSTOMER_ID,
    W2_ORDER_ID,
    W2_EXPECTED_ITEM_COUNT,
    W2_EXPECTED_PAYMENT_COUNT,
    W3_CUSTOMER_UNIQUE_ID,
    W3_EXPECTED_ORDER_COUNT,
    W4_ORDER_STATUS,
    W4_START_TIMESTAMP,
    W4_END_TIMESTAMP_EXCLUSIVE,
    W4_EXPECTED_ORDER_COUNT,
    W7_ORDER_ID,
    W7_ORIGINAL_STATUS,
    W7_TEMPORARY_STATUS,
)

# Expected aggregate totals, verified against all three databases.
W5_EXPECTED = {
    "boleto": (19784, 2869361.27),
    "credit_card": (76795, 12542084.19),
    "debit_card": (1529, 217989.79),
    "not_defined": (3, 0.00),
    "voucher": (5775, 379436.87),
}

# W6 expected top 10: category, item count, sales, freight.
W6_EXPECTED_TOP10 = [
    ("health_beauty", 9670, 1258681.34, 182566.73),
    ("watches_gifts", 5991, 1205005.68, 100535.93),
    ("bed_bath_table", 11115, 1036988.68, 204693.04),
    ("sports_leisure", 8641, 988048.97, 168607.51),
    ("computers_accessories", 7827, 911954.32, 147318.08),
    ("furniture_decor", 8334, 729762.49, 172749.30),
    ("cool_stuff", 3796, 635290.85, 84039.10),
    ("housewares", 6964, 632248.66, 146149.11),
    ("auto", 4235, 592720.11, 92664.21),
    ("garden_tools", 4347, 485256.46, 98962.75),
]