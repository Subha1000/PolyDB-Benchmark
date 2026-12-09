
"""Fixed, reproducible input parameters for PolyDB-Benchmark.

Source: PostgreSQL discovery against the Olist dataset.
These are logical identifiers shared across PostgreSQL, MongoDB,
and CockroachDB.

Do not change database records while importing this module.
W7 temporarily updates one record during its measured test and
must restore the original status afterward.
"""

# W1 - Point lookup
W1_CUSTOMER_ID = "00012a2ce6f8dcda20d059ce98491703"

# W2 - Order with related items and payments
W2_ORDER_ID = "1c11d0f4353b31ac3417fbfa5f0f2a8a"
W2_EXPECTED_ITEM_COUNT = 7
W2_EXPECTED_PAYMENT_COUNT = 3

# W3 - Customer order history
W3_CUSTOMER_UNIQUE_ID = "8d50f5eadf50201ccdcedfb9e2ac8455"
W3_EXPECTED_ORDER_COUNT = 17

# W4 - Filtered order search
W4_ORDER_STATUS = "delivered"
W4_START_TIMESTAMP = "2017-11-01 00:00:00"
W4_END_TIMESTAMP_EXCLUSIVE = "2017-12-01 00:00:00"
W4_EXPECTED_ORDER_COUNT = 7289

# W7 - Single-record update and restoration
W7_ORDER_ID = "1c11d0f4353b31ac3417fbfa5f0f2a8a"
W7_ORIGINAL_STATUS = "delivered"
W7_TEMPORARY_STATUS = "shipped"

# Proposed formal benchmark execution protocol.
# Each database/workload combination receives 90 measured samples.
# Repeated rounds are measurement blocks, not statistically
# independent experiments.
WARMUP_ITERATIONS = 3
MEASURED_ITERATIONS = 30
INDEPENDENT_ROUNDS = 3
