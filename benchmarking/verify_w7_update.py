
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

import psycopg2
from pymongo import MongoClient
from config import POSTGRES_CONFIG, MONGO_CONFIG, COCKROACH_CONFIG


ORDER_ID = "1c11d0f4353b31ac3417fbfa5f0f2a8a"
ORIGINAL_STATUS = "delivered"
TEST_STATUS = "shipped"


def verify_sql_database(name, config):
    connection = psycopg2.connect(**config)

    try:
        connection.autocommit = False

        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT order_status FROM orders WHERE order_id = %s",
                (ORDER_ID,),
            )
            row = cursor.fetchone()

            if row is None or row[0] != ORIGINAL_STATUS:
                raise RuntimeError(
                    f"{name}: unexpected initial status: "
                    f"{None if row is None else row[0]}"
                )

            cursor.execute(
                """
                UPDATE orders
                SET order_status = %s
                WHERE order_id = %s
                """,
                (TEST_STATUS, ORDER_ID),
            )

            if cursor.rowcount != 1:
                raise RuntimeError(
                    f"{name}: expected one updated row; "
                    f"got {cursor.rowcount}"
                )

            cursor.execute(
                "SELECT order_status FROM orders WHERE order_id = %s",
                (ORDER_ID,),
            )
            updated_status = cursor.fetchone()[0]

            if updated_status != TEST_STATUS:
                raise RuntimeError(
                    f"{name}: update verification failed: "
                    f"{updated_status}"
                )

            print(f"{name}: delivered -> shipped PASS")

        # Roll back the test update so the original data remains unchanged.
        connection.rollback()

        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT order_status FROM orders WHERE order_id = %s",
                (ORDER_ID,),
            )
            restored_status = cursor.fetchone()[0]

            if restored_status != ORIGINAL_STATUS:
                raise RuntimeError(
                    f"{name}: rollback verification failed: "
                    f"{restored_status}"
                )

        print(f"{name}: restored to delivered PASS")

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def verify_mongodb():
    client = MongoClient(
        host=MONGO_CONFIG["host"],
        port=MONGO_CONFIG["port"],
        username=MONGO_CONFIG["username"],
        password=MONGO_CONFIG["password"],
        authSource=MONGO_CONFIG["authSource"],
    )

    try:
        orders = client["benchmark_db"]["orders"]

        document = orders.find_one(
            {"order_id": ORDER_ID},
            {"order_status": 1},
        )

        if document is None:
            raise RuntimeError("MongoDB: selected order not found")

        if document.get("order_status") != ORIGINAL_STATUS:
            raise RuntimeError(
                "MongoDB: unexpected initial status: "
                f"{document.get('order_status')}"
            )

        try:
            result = orders.update_one(
                {
                    "order_id": ORDER_ID,
                    "order_status": ORIGINAL_STATUS,
                },
                {"$set": {"order_status": TEST_STATUS}},
            )

            if result.matched_count != 1 or result.modified_count != 1:
                raise RuntimeError(
                    "MongoDB: expected exactly one modified document"
                )

            updated = orders.find_one(
                {"order_id": ORDER_ID},
                {"order_status": 1},
            )

            if updated.get("order_status") != TEST_STATUS:
                raise RuntimeError("MongoDB: update verification failed")

            print("MongoDB: delivered -> shipped PASS")

        finally:
            # Restore the original value even if update verification fails.
            current = orders.find_one(
                {"order_id": ORDER_ID},
                {"order_status": 1},
            )

            if current is not None and current.get("order_status") == TEST_STATUS:
                restore = orders.update_one(
                    {
                        "order_id": ORDER_ID,
                        "order_status": TEST_STATUS,
                    },
                    {"$set": {"order_status": ORIGINAL_STATUS}},
                )

                if restore.modified_count != 1:
                    raise RuntimeError(
                        "MongoDB: restoration update failed"
                    )

        restored = orders.find_one(
            {"order_id": ORDER_ID},
            {"order_status": 1},
        )

        if restored is None or restored.get("order_status") != ORIGINAL_STATUS:
            raise RuntimeError("MongoDB: restoration verification failed")

        print("MongoDB: restored to delivered PASS")

    finally:
        client.close()


def main():
    print("W7 Update and Restoration Verification")
    print(f"Order ID: {ORDER_ID}")
    print(f"Test update: {ORIGINAL_STATUS} -> {TEST_STATUS}")
    print("")

    verify_sql_database("PostgreSQL", POSTGRES_CONFIG)
    verify_mongodb()
    verify_sql_database("CockroachDB", COCKROACH_CONFIG)

    print("")
    print("FINAL RESULT: ALL CHECKS PASSED")
    print("All databases retain the original order status.")


if __name__ == "__main__":
    main()
