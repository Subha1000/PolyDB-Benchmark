from pathlib import Path
import sys

import psycopg2
from psycopg2 import sql

PROJECT_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(PROJECT_ROOT))

from config import COCKROACH_CONFIG

TABLES = [
    "customers",
    "sellers",
    "products",
    "category_translations",
    "orders",
    "order_items",
    "order_payments",
    "order_reviews",
    "geolocation",
]


def main():
    conn = psycopg2.connect(**COCKROACH_CONFIG)

    try:
        with conn.cursor() as cursor:
            print("=" * 60)
            print("COCKROACHDB EMPTY TABLE VERIFICATION")
            print("=" * 60)

            all_empty = True

            for table in TABLES:
                cursor.execute(
                    sql.SQL("SELECT COUNT(*) FROM {}").format(
                        sql.Identifier(table)
                    )
                )

                count = cursor.fetchone()[0]
                passed = count == 0

                print(
                    f"{table}: "
                    f"{'PASS' if passed else 'NOT EMPTY'} "
                    f"| Rows: {count:,}"
                )

                if not passed:
                    all_empty = False

            print("=" * 60)
            print(
                "ALL NINE TABLES ARE EMPTY"
                if all_empty
                else "WARNING: SOME TABLES CONTAIN DATA"
            )

    finally:
        conn.close()


if __name__ == "__main__":
    main()