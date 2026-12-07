
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

import psycopg2
from pymongo import MongoClient

from config import POSTGRES_CONFIG, COCKROACH_CONFIG, MONGO_CONFIG

ORDER_ID = "1c11d0f4353b31ac3417fbfa5f0f2a8a"
EXPECTED_STATUS = "delivered"


def get_sql_status(db_config):
    connection = psycopg2.connect(**db_config)
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT order_status FROM orders WHERE order_id = %s",
                (ORDER_ID,),
            )
            row = cursor.fetchone()
            return row[0] if row else None
    finally:
        connection.close()


def get_mongo_status():
    client = MongoClient(
        host=MONGO_CONFIG["host"],
        port=MONGO_CONFIG["port"],
        username=MONGO_CONFIG["username"],
        password=MONGO_CONFIG["password"],
        authSource=MONGO_CONFIG["authSource"],
    )
    try:
        document = client["benchmark_db"]["orders"].find_one(
            {"order_id": ORDER_ID},
            {"_id": 0, "order_status": 1},
        )
        return document["order_status"] if document else None
    finally:
        client.close()


def main():
    results = {
        "PostgreSQL": get_sql_status(POSTGRES_CONFIG),
        "MongoDB": get_mongo_status(),
        "CockroachDB": get_sql_status(COCKROACH_CONFIG),
    }

    print("W7 Update Input Verification")
    print(f"Order ID: {ORDER_ID}")
    print(f"Expected original status: {EXPECTED_STATUS}\n")

    all_passed = True

    for database, status in results.items():
        passed = status == EXPECTED_STATUS
        all_passed = all_passed and passed
        print(
            f"{database}: status={status!r} "
            f"{'PASS' if passed else 'FAIL'}"
        )

    print(
        "\nFINAL RESULT: "
        + ("ALL CHECKS PASSED" if all_passed else "CHECK FAILED")
    )

    if not all_passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
