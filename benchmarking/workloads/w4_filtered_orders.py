"""W4: Retrieve orders matching status and purchase timestamp filters."""

from datetime import datetime

from benchmarking.connections import (
    connect_postgres,
    connect_cockroach,
    connect_mongodb,
)
from benchmarking.workloads.inputs import (
    W4_ORDER_STATUS,
    W4_START_TIMESTAMP,
    W4_END_TIMESTAMP_EXCLUSIVE,
    W4_EXPECTED_ORDER_COUNT,
)


def _fetch_relational_filtered_orders(connection):
    """Retrieve all matching orders from a relational database."""
    start = datetime.fromisoformat(W4_START_TIMESTAMP)
    end = datetime.fromisoformat(W4_END_TIMESTAMP_EXCLUSIVE)

    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT *
            FROM orders
            WHERE order_status = %s
              AND order_purchase_timestamp >= %s
              AND order_purchase_timestamp < %s
            ORDER BY order_purchase_timestamp, order_id
            """,
            (W4_ORDER_STATUS, start, end),
        )
        return cursor.fetchall()


def postgres_w4(connection=None):
    """Run W4 against PostgreSQL."""
    own_connection = connection is None

    if own_connection:
        connection = connect_postgres()

    try:
        return _fetch_relational_filtered_orders(connection)
    finally:
        if own_connection:
            connection.close()


def cockroach_w4(connection=None):
    """Run W4 against CockroachDB."""
    own_connection = connection is None

    if own_connection:
        connection = connect_cockroach()

    try:
        return _fetch_relational_filtered_orders(connection)
    finally:
        if own_connection:
            connection.close()


def mongodb_w4(db=None):
    """Run W4 against MongoDB."""
    own_client = db is None

    if own_client:
        client, db = connect_mongodb()

    try:
        return list(
            db.orders.find(
                {
                    "order_status": W4_ORDER_STATUS,
                    "order_purchase_timestamp": {
                        "$gte": W4_START_TIMESTAMP,
                        "$lt": W4_END_TIMESTAMP_EXCLUSIVE,
                    },
                }
            ).sort(
                [("order_purchase_timestamp", 1), ("_id", 1)]
            )
        )
    finally:
        if own_client:
            client.close()


def validate_w4_result(result, database_name):
    """Validate the expected number of matching orders."""
    actual_count = len(result)

    if actual_count != W4_EXPECTED_ORDER_COUNT:
        raise AssertionError(
            f"{database_name}: expected {W4_EXPECTED_ORDER_COUNT} orders, "
            f"received {actual_count}"
        )

    return True