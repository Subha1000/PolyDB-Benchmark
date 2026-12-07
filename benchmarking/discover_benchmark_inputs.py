"""Discover reproducible inputs for the PolyDB benchmark workloads.

This script is read-only. It queries PostgreSQL to identify candidate
records and distributions for W2, W3, W4, and W7.

Run from the project root:
    python benchmarking/discover_benchmark_inputs.py
"""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import psycopg2
from config import POSTGRES_CONFIG


W2_QUERY = """
    SELECT
        o.order_id,
        COUNT(DISTINCT oi.order_item_id) AS item_count,
        COUNT(DISTINCT op.payment_sequential) AS payment_count
    FROM orders o
    JOIN order_items oi ON oi.order_id = o.order_id
    JOIN order_payments op ON op.order_id = o.order_id
    GROUP BY o.order_id
    HAVING COUNT(DISTINCT oi.order_item_id) >= 2
       AND COUNT(DISTINCT op.payment_sequential) >= 2
    ORDER BY item_count DESC, payment_count DESC, o.order_id
    LIMIT 5
"""

W3_QUERY = """
    SELECT
        c.customer_unique_id,
        COUNT(*) AS order_count,
        MIN(o.order_purchase_timestamp) AS first_order,
        MAX(o.order_purchase_timestamp) AS last_order
    FROM customers c
    JOIN orders o ON o.customer_id = c.customer_id
    GROUP BY c.customer_unique_id
    HAVING COUNT(*) >= 2
    ORDER BY order_count DESC, c.customer_unique_id
    LIMIT 5
"""

W4_STATUS_QUERY = """
    SELECT order_status, COUNT(*)
    FROM orders
    GROUP BY order_status
    ORDER BY COUNT(*) DESC
"""

W4_MONTH_QUERY = """
    SELECT
        DATE_TRUNC('month', order_purchase_timestamp) AS month,
        COUNT(*) AS order_count
    FROM orders
    WHERE order_status = 'delivered'
    GROUP BY DATE_TRUNC('month', order_purchase_timestamp)
    ORDER BY order_count DESC
    LIMIT 8
"""

DATE_RANGE_QUERY = """
    SELECT
        MIN(order_purchase_timestamp),
        MAX(order_purchase_timestamp)
    FROM orders
"""

W7_QUERY = """
    SELECT order_id, order_status
    FROM orders
    WHERE order_status IN ('delivered', 'shipped', 'processing')
    ORDER BY order_status, order_id
    LIMIT 10
"""


def print_results(cursor, title, query):
    print(f"\n========== {title} ==========")
    cursor.execute(query)
    rows = cursor.fetchall()

    if not rows:
        print("No matching records found.")
        return

    for row in rows:
        print(row)


def main():
    print("PolyDB-Benchmark: Input Discovery")
    print("Database: PostgreSQL")
    print("Mode: READ ONLY")

    connection = psycopg2.connect(**POSTGRES_CONFIG)

    try:
        with connection.cursor() as cursor:
            cursor.execute("SET TRANSACTION READ ONLY")

            print_results(
                cursor,
                "W2: ORDERS WITH MULTIPLE ITEMS AND PAYMENTS",
                W2_QUERY,
            )

            print_results(
                cursor,
                "W3: CUSTOMERS WITH MULTIPLE ORDERS",
                W3_QUERY,
            )

            print_results(
                cursor,
                "W4: ORDER STATUS DISTRIBUTION",
                W4_STATUS_QUERY,
            )

            print_results(
                cursor,
                "W4: MONTHLY DELIVERED ORDER COUNTS",
                W4_MONTH_QUERY,
            )

            print_results(
                cursor,
                "DATASET PURCHASE DATE RANGE",
                DATE_RANGE_QUERY,
            )

            print_results(
                cursor,
                "W7: CANDIDATE ORDERS FOR UPDATE TEST",
                W7_QUERY,
            )

    finally:
        connection.rollback()
        connection.close()

    print("\nDiscovery completed. No database records were modified.")


if __name__ == "__main__":
    main()
