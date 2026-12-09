
from pathlib import Path
import sys

import psycopg2
from psycopg2 import sql

PROJECT_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(PROJECT_ROOT))

from config import COCKROACH_CONFIG


def check_unique_key(cursor, table, columns, label):
    """Check for duplicate values in a primary or composite key."""
    column_sql = sql.SQL(", ").join(
        sql.Identifier(column) for column in columns
    )

    query = sql.SQL("""
        SELECT COUNT(*)
        FROM (
            SELECT {columns}
            FROM {table}
            GROUP BY {columns}
            HAVING COUNT(*) > 1
        ) duplicates
    """).format(
        columns=column_sql,
        table=sql.Identifier(table),
    )

    cursor.execute(query)
    duplicates = cursor.fetchone()[0]

    print(
        f"{label}: "
        f"{'PASS' if duplicates == 0 else 'FAIL'} "
        f"| Duplicate keys: {duplicates:,}"
    )

    return duplicates == 0


def check_foreign_key(cursor, child_table, child_column,
                      parent_table, parent_column):
    """Check for non-NULL child references without a parent."""
    query = sql.SQL("""
        SELECT COUNT(*)
        FROM {child} c
        LEFT JOIN {parent} p
          ON c.{child_column} = p.{parent_column}
        WHERE c.{child_column} IS NOT NULL
          AND p.{parent_column} IS NULL
    """).format(
        child=sql.Identifier(child_table),
        parent=sql.Identifier(parent_table),
        child_column=sql.Identifier(child_column),
        parent_column=sql.Identifier(parent_column),
    )

    cursor.execute(query)
    unmatched = cursor.fetchone()[0]

    label = (
        f"{child_table}.{child_column} -> "
        f"{parent_table}.{parent_column}"
    )

    print(
        f"{label}: "
        f"{'PASS' if unmatched == 0 else 'FAIL'} "
        f"| Unmatched references: {unmatched:,}"
    )

    return unmatched == 0


def main():
    print("=" * 65)
    print("COCKROACHDB DATA INTEGRITY VALIDATION")
    print("=" * 65)

    connection = psycopg2.connect(**COCKROACH_CONFIG)

    all_passed = True

    try:
        with connection.cursor() as cursor:

            # -------------------------------------------------
            # 1. PRIMARY KEY AND COMPOSITE KEY VALIDATION
            # -------------------------------------------------
            print("\n========== PRIMARY KEY VALIDATION ==========")

            primary_keys = [
                ("customers", ["customer_id"]),
                ("sellers", ["seller_id"]),
                ("products", ["product_id"]),
                ("orders", ["order_id"]),
                ("order_items", ["order_id", "order_item_id"]),
                ("order_payments", ["order_id", "payment_sequential"]),
                ("order_reviews", ["review_id", "order_id"]),
                ("category_translations", ["product_category_name"]),
                ("geolocation", ["geolocation_record_id"]),
            ]

            for table, columns in primary_keys:
                label = f"{table} ({', '.join(columns)})"

                passed = check_unique_key(
                    cursor, table, columns, label
                )
                all_passed = all_passed and passed

            # -------------------------------------------------
            # 2. FOREIGN KEY VALIDATION
            # -------------------------------------------------
            print("\n========== FOREIGN KEY VALIDATION ==========")

            foreign_keys = [
                ("orders", "customer_id", "customers", "customer_id"),
                ("order_items", "order_id", "orders", "order_id"),
                ("order_items", "product_id", "products", "product_id"),
                ("order_items", "seller_id", "sellers", "seller_id"),
                ("order_payments", "order_id", "orders", "order_id"),
                ("order_reviews", "order_id", "orders", "order_id"),
            ]

            for child, child_col, parent, parent_col in foreign_keys:
                passed = check_foreign_key(
                    cursor, child, child_col, parent, parent_col
                )
                all_passed = all_passed and passed

            # -------------------------------------------------
            # 3. GEOGRAPHY RECORD ID VALIDATION
            # -------------------------------------------------
            print("\n========== GEOLOCATION VALIDATION ==========")

            cursor.execute("""
                SELECT
                    COUNT(*) AS total_rows,
                    COUNT(DISTINCT geolocation_record_id) AS unique_ids,
                    MIN(geolocation_record_id) AS minimum_id,
                    MAX(geolocation_record_id) AS maximum_id
                FROM geolocation
            """)

            total, unique_ids, minimum_id, maximum_id = cursor.fetchone()

            geo_passed = (
                total == 1_000_163
                and unique_ids == total
                and minimum_id == 1
                and maximum_id == total
            )

            print(f"Total records: {total:,}")
            print(f"Unique record IDs: {unique_ids:,}")
            print(f"Minimum record ID: {minimum_id}")
            print(f"Maximum record ID: {maximum_id}")
            print(
                "Deterministic ID range: "
                f"{'PASS' if geo_passed else 'FAIL'}"
            )

            all_passed = all_passed and geo_passed

        print("\n" + "=" * 65)

        if all_passed:
            print("ALL DATA INTEGRITY CHECKS PASSED")
        else:
            print("DATA INTEGRITY VALIDATION FAILED")

        print("=" * 65)

        if not all_passed:
            sys.exit(1)

    finally:
        connection.close()


if __name__ == "__main__":
    main()
