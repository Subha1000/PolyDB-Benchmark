"""W3: Retrieve all orders associated with a customer_unique_id."""

from benchmarking.connections import (
    connect_postgres,
    connect_cockroach,
    connect_mongodb,
)
from benchmarking.workloads.inputs import (
    W3_CUSTOMER_UNIQUE_ID,
    W3_EXPECTED_ORDER_COUNT,
)


def _fetch_relational_customer_orders(connection):
    """Retrieve all orders for the underlying customer."""
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT o.*
            FROM orders o
            JOIN customers c
                ON c.customer_id = o.customer_id
            WHERE c.customer_unique_id = %s
            ORDER BY o.order_purchase_timestamp, o.order_id
            """,
            (W3_CUSTOMER_UNIQUE_ID,),
        )
        return cursor.fetchall()


def postgres_w3(connection=None):
    """Retrieve customer order history from PostgreSQL."""
    own_connection = connection is None

    if own_connection:
        connection = connect_postgres()

    try:
        return _fetch_relational_customer_orders(connection)
    finally:
        if own_connection:
            connection.close()


def cockroach_w3(connection=None):
    """Retrieve customer order history from CockroachDB."""
    own_connection = connection is None

    if own_connection:
        connection = connect_cockroach()

    try:
        return _fetch_relational_customer_orders(connection)
    finally:
        if own_connection:
            connection.close()


def mongodb_w3(db=None):
    """Retrieve customer order history from MongoDB."""
    own_client = db is None

    if own_client:
        client, db = connect_mongodb()

    try:
        customer_ids = db.customers.distinct(
            "customer_id",
            {"customer_unique_id": W3_CUSTOMER_UNIQUE_ID},
        )

        return list(
            db.orders.find(
                {"customer_id": {"$in": customer_ids}}
            ).sort(
                [
                    ("order_purchase_timestamp", 1),
                    ("_id", 1),
                ]
            )
        )
    finally:
        if own_client:
            client.close()


def validate_w3_result(result, database_name):
    """Validate the expected number of customer orders."""
    order_count = len(result)

    if order_count != W3_EXPECTED_ORDER_COUNT:
        raise AssertionError(
            f"{database_name}: expected {W3_EXPECTED_ORDER_COUNT} orders, "
            f"found {order_count}."
        )

    return True