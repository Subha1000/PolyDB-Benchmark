"""W2: Retrieve one order with its related items and payments."""

from benchmarking.connections import (
    connect_postgres,
    connect_cockroach,
    connect_mongodb,
)
from benchmarking.workloads.inputs import (
    W2_ORDER_ID,
    W2_EXPECTED_ITEM_COUNT,
    W2_EXPECTED_PAYMENT_COUNT,
)


def _fetch_relational_order(connection):
    """Fetch an order and its child records using separate queries."""
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT * FROM orders WHERE order_id = %s",
            (W2_ORDER_ID,),
        )
        order = cursor.fetchone()

        cursor.execute(
            """
            SELECT *
            FROM order_items
            WHERE order_id = %s
            ORDER BY order_item_id
            """,
            (W2_ORDER_ID,),
        )
        items = cursor.fetchall()

        cursor.execute(
            """
            SELECT *
            FROM order_payments
            WHERE order_id = %s
            ORDER BY payment_sequential
            """,
            (W2_ORDER_ID,),
        )
        payments = cursor.fetchall()

    return {
        "order": order,
        "items": items,
        "payments": payments,
    }


def postgres_w2(connection=None):
    """Retrieve an order and related data from PostgreSQL."""
    own_connection = connection is None

    if own_connection:
        connection = connect_postgres()

    try:
        return _fetch_relational_order(connection)
    finally:
        if own_connection:
            connection.close()


def cockroach_w2(connection=None):
    """Retrieve an order and related data from CockroachDB."""
    own_connection = connection is None

    if own_connection:
        connection = connect_cockroach()

    try:
        return _fetch_relational_order(connection)
    finally:
        if own_connection:
            connection.close()


def mongodb_w2(db=None):
    """Retrieve an order and its embedded data from MongoDB."""
    own_client = db is None

    if own_client:
        client, db = connect_mongodb()

    try:
        return db.orders.find_one({"_id": W2_ORDER_ID})
    finally:
        if own_client:
            client.close()


def validate_w2_result(result, database_name):
    """Validate the expected order, item, and payment counts."""
    if database_name == "MongoDB":
        if result is None:
            raise AssertionError("Order was not found in MongoDB.")

        item_count = len(result.get("order_items", []))
        payment_count = len(result.get("payments", []))
        order_found = True
    else:
        order_found = result["order"] is not None
        item_count = len(result["items"])
        payment_count = len(result["payments"])

    if not order_found:
        raise AssertionError(f"Order was not found in {database_name}.")

    if item_count != W2_EXPECTED_ITEM_COUNT:
        raise AssertionError(
            f"{database_name}: expected {W2_EXPECTED_ITEM_COUNT} items, "
            f"found {item_count}."
        )

    if payment_count != W2_EXPECTED_PAYMENT_COUNT:
        raise AssertionError(
            f"{database_name}: expected {W2_EXPECTED_PAYMENT_COUNT} payments, "
            f"found {payment_count}."
        )

    return True