"""W5: Aggregate payment counts and values by payment type."""

from benchmarking.connections import (
    connect_postgres,
    connect_cockroach,
    connect_mongodb,
)
from benchmarking.workloads.inputs import W5_EXPECTED


def _fetch_relational_payment_aggregation(connection):
    """Group payment records by payment type in a relational database."""
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT
                payment_type,
                COUNT(*) AS payment_count,
                SUM(payment_value) AS total_payment_value
            FROM order_payments
            GROUP BY payment_type
            ORDER BY payment_type
            """
        )
        return cursor.fetchall()


def postgres_w5(connection=None):
    """Run W5 against PostgreSQL."""
    own_connection = connection is None

    if own_connection:
        connection = connect_postgres()

    try:
        return _fetch_relational_payment_aggregation(connection)
    finally:
        if own_connection:
            connection.close()


def cockroach_w5(connection=None):
    """Run W5 against CockroachDB."""
    own_connection = connection is None

    if own_connection:
        connection = connect_cockroach()

    try:
        return _fetch_relational_payment_aggregation(connection)
    finally:
        if own_connection:
            connection.close()


def mongodb_w5(db=None):
    """Aggregate embedded payment records in MongoDB order documents."""
    own_client = db is None

    if own_client:
        client, db = connect_mongodb()

    try:
        pipeline = [
            {"$unwind": "$payments"},
            {
                "$group": {
                    "_id": "$payments.payment_type",
                    "payment_count": {"$sum": 1},
                    "total_payment_value": {
                        "$sum": "$payments.payment_value"
                    },
                }
            },
            {"$sort": {"_id": 1}},
        ]

        return list(db.orders.aggregate(pipeline))
    finally:
        if own_client:
            client.close()


def validate_w5_result(result, database_name):
    """Validate payment counts and totals against known expected values."""
    actual = {}

    for row in result:
        if database_name == "MongoDB":
            payment_type = row["_id"]
            count = row["payment_count"]
            total = float(row["total_payment_value"])
        else:
            payment_type = row[0]
            count = row[1]
            total = float(row[2])

        actual[payment_type] = (count, total)

    if set(actual) != set(W5_EXPECTED):
        raise AssertionError(
            f"{database_name}: payment types do not match expected types. "
            f"Expected {sorted(W5_EXPECTED)}, received {sorted(actual)}"
        )

    for payment_type, (expected_count, expected_total) in W5_EXPECTED.items():
        actual_count, actual_total = actual[payment_type]

        if actual_count != expected_count:
            raise AssertionError(
                f"{database_name}: {payment_type} expected "
                f"{expected_count} records, received {actual_count}"
            )

        if abs(actual_total - expected_total) > 0.01:
            raise AssertionError(
                f"{database_name}: {payment_type} expected total "
                f"{expected_total:.2f}, received {actual_total:.2f}"
            )

    return True