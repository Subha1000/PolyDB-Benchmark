import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from pymongo import MongoClient
import psycopg2

from config import (
    POSTGRES_CONFIG,
    MONGO_CONFIG,
    COCKROACH_CONFIG,
)

CUSTOMER_ID = "00012a2ce6f8dcda20d059ce98491703"
CUSTOMER_UNIQUE_ID = "8d50f5eadf50201ccdcedfb9e2ac8455"
ORDER_ID = "1c11d0f4353b31ac3417fbfa5f0f2a8a"

EXPECTED = {
    "W1_customer_count": 1,
    "W2_item_count": 7,
    "W2_payment_count": 3,
    "W3_order_count": 17,
    "W4_order_count": 7289,
    "W5_payment_count": 103886,
    "W6_item_count": 112650,
}

def verify_postgres():
    conn = psycopg2.connect(**POSTGRES_CONFIG)
    cur = conn.cursor()

    results = {}

    cur.execute(
        "SELECT COUNT(*) FROM customers WHERE customer_id = %s",
        (CUSTOMER_ID,),
    )
    results["W1_customer_count"] = cur.fetchone()[0]

    cur.execute(
        "SELECT COUNT(*) FROM order_items WHERE order_id = %s",
        (ORDER_ID,),
    )
    results["W2_item_count"] = cur.fetchone()[0]

    cur.execute(
        "SELECT COUNT(*) FROM order_payments WHERE order_id = %s",
        (ORDER_ID,),
    )
    results["W2_payment_count"] = cur.fetchone()[0]

    cur.execute(
        """
        SELECT COUNT(*)
        FROM orders o
        JOIN customers c ON c.customer_id = o.customer_id
        WHERE c.customer_unique_id = %s
        """,
        (CUSTOMER_UNIQUE_ID,),
    )
    results["W3_order_count"] = cur.fetchone()[0]

    cur.execute(
        """
        SELECT COUNT(*)
        FROM orders
        WHERE order_status = 'delivered'
          AND order_purchase_timestamp >= '2017-11-01'
          AND order_purchase_timestamp < '2017-12-01'
        """
    )
    results["W4_order_count"] = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM order_payments")
    results["W5_payment_count"] = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM order_items")
    results["W6_item_count"] = cur.fetchone()[0]

    cur.close()
    conn.close()
    return results


def verify_mongodb():
    client = MongoClient(
        host=MONGO_CONFIG["host"],
        port=MONGO_CONFIG["port"],
        username=MONGO_CONFIG["username"],
        password=MONGO_CONFIG["password"],
        authSource=MONGO_CONFIG["authSource"],
        serverSelectionTimeoutMS=5000,
    )

    db = client["benchmark_db"]
    db.command("ping")

    results = {}

    results["W1_customer_count"] = db.customers.count_documents(
        {"_id": CUSTOMER_ID}
    )

    order = db.orders.find_one(
        {"_id": ORDER_ID},
        {"order_items": 1, "payments": 1},
    )

    results["W2_item_count"] = (
        len(order.get("order_items", [])) if order else 0
    )
    results["W2_payment_count"] = (
        len(order.get("payments", [])) if order else 0
    )

    customer_ids = db.customers.distinct(
        "customer_id",
        {"customer_unique_id": CUSTOMER_UNIQUE_ID},
    )

    results["W3_order_count"] = db.orders.count_documents(
        {"customer_id": {"$in": customer_ids}}
    )

    results["W4_order_count"] = db.orders.count_documents(
        {
            "order_status": "delivered",
            "order_purchase_timestamp": {
                "$gte": "2017-11-01",
                "$lt": "2017-12-01",
            },
        }
    )

    results["W5_payment_count"] = sum(
        len(doc.get("payments", []))
        for doc in db.orders.find({}, {"payments": 1})
    )

    results["W6_item_count"] = sum(
        len(doc.get("order_items", []))
        for doc in db.orders.find({}, {"order_items": 1})
    )

    client.close()
    return results


def verify_cockroach():
    conn = psycopg2.connect(**COCKROACH_CONFIG)
    cur = conn.cursor()

    results = {}

    cur.execute(
        "SELECT COUNT(*) FROM customers WHERE customer_id = %s",
        (CUSTOMER_ID,),
    )
    results["W1_customer_count"] = cur.fetchone()[0]

    cur.execute(
        "SELECT COUNT(*) FROM order_items WHERE order_id = %s",
        (ORDER_ID,),
    )
    results["W2_item_count"] = cur.fetchone()[0]

    cur.execute(
        "SELECT COUNT(*) FROM order_payments WHERE order_id = %s",
        (ORDER_ID,),
    )
    results["W2_payment_count"] = cur.fetchone()[0]

    cur.execute(
        """
        SELECT COUNT(*)
        FROM orders o
        JOIN customers c ON c.customer_id = o.customer_id
        WHERE c.customer_unique_id = %s
        """,
        (CUSTOMER_UNIQUE_ID,),
    )
    results["W3_order_count"] = cur.fetchone()[0]

    cur.execute(
        """
        SELECT COUNT(*)
        FROM orders
        WHERE order_status = 'delivered'
          AND order_purchase_timestamp >= '2017-11-01'
          AND order_purchase_timestamp < '2017-12-01'
        """
    )
    results["W4_order_count"] = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM order_payments")
    results["W5_payment_count"] = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM order_items")
    results["W6_item_count"] = cur.fetchone()[0]

    cur.close()
    conn.close()
    return results


def display_results(database_name, results):
    print(f"\n========== {database_name} ==========")
    all_passed = True

    for key, expected in EXPECTED.items():
        actual = results.get(key)
        passed = actual == expected
        all_passed = all_passed and passed

        status = "PASS" if passed else "FAIL"
        print(
            f"{key}: expected={expected}, "
            f"actual={actual} [{status}]"
        )

    return all_passed


def main():
    print("PolyDB-Benchmark: Benchmark Input Verification")
    print("READ ONLY - No database records will be modified.")

    all_passed = True

    for name, verify in [
        ("POSTGRESQL", verify_postgres),
        ("MONGODB", verify_mongodb),
        ("COCKROACHDB", verify_cockroach),
    ]:
        try:
            results = verify()
            passed = display_results(name, results)
            all_passed = all_passed and passed
        except Exception as exc:
            all_passed = False
            print(f"\n========== {name} ==========")
            print(f"ERROR: {type(exc).__name__}: {exc}")

    print("\n========== FINAL RESULT ==========")
    print(
        "ALL CHECKS PASSED"
        if all_passed
        else "ONE OR MORE CHECKS FAILED"
    )


if __name__ == "__main__":
    main()
