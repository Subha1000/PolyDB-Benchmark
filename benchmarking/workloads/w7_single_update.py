"""W7: Measure a single-record status update and restore original status."""

from time import perf_counter_ns

from benchmarking.connections import (
    connect_postgres,
    connect_cockroach,
    connect_mongodb,
)
from benchmarking.workloads.inputs import (
    W7_ORDER_ID,
    W7_ORIGINAL_STATUS,
    W7_TEMPORARY_STATUS,
)


def _relational_w7(connection, database_name):
    """Measure one committed update; restore the original status afterward."""
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT order_status
                FROM orders
                WHERE order_id = %s
                """,
                (W7_ORDER_ID,),
            )
            row = cursor.fetchone()

            if row is None:
                raise AssertionError(f"{database_name}: order not found")

            if row[0] != W7_ORIGINAL_STATUS:
                raise AssertionError(
                    f"{database_name}: expected original status "
                    f"{W7_ORIGINAL_STATUS}, found {row[0]}"
                )

            start = perf_counter_ns()

            cursor.execute(
                """
                UPDATE orders
                SET order_status = %s
                WHERE order_id = %s
                  AND order_status = %s
                """,
                (
                    W7_TEMPORARY_STATUS,
                    W7_ORDER_ID,
                    W7_ORIGINAL_STATUS,
                ),
            )

            if cursor.rowcount != 1:
                raise AssertionError(
                    f"{database_name}: expected one updated row, "
                    f"updated {cursor.rowcount}"
                )

            connection.commit()
            elapsed_ns = perf_counter_ns() - start

            return elapsed_ns

    except Exception:
        connection.rollback()
        raise

    finally:
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE orders
                    SET order_status = %s
                    WHERE order_id = %s
                      AND order_status = %s
                    """,
                    (
                        W7_ORIGINAL_STATUS,
                        W7_ORDER_ID,
                        W7_TEMPORARY_STATUS,
                    ),
                )
            connection.commit()

            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT order_status
                    FROM orders
                    WHERE order_id = %s
                    """,
                    (W7_ORDER_ID,),
                )
                restored = cursor.fetchone()

                if restored is None or restored[0] != W7_ORIGINAL_STATUS:
                    raise AssertionError(
                        f"{database_name}: original status was not restored"
                    )
        except Exception:
            connection.rollback()
            raise


def postgres_w7(connection=None):
    """Run W7 against PostgreSQL."""
    own_connection = connection is None

    if own_connection:
        connection = connect_postgres()

    try:
        return _relational_w7(connection, "PostgreSQL")
    finally:
        if own_connection:
            connection.close()


def cockroach_w7(connection=None):
    """Run W7 against CockroachDB."""
    own_connection = connection is None

    if own_connection:
        connection = connect_cockroach()

    try:
        return _relational_w7(connection, "CockroachDB")
    finally:
        if own_connection:
            connection.close()


def mongodb_w7(db=None):
    """Measure one acknowledged MongoDB update and restore the original status."""
    own_client = db is None

    if own_client:
        client, db = connect_mongodb()

    try:
        orders = db.orders
        original = orders.find_one(
            {"_id": W7_ORDER_ID},
            {"order_status": 1},
        )

        if original is None:
            raise AssertionError("MongoDB: order not found")

        if original.get("order_status") != W7_ORIGINAL_STATUS:
            raise AssertionError(
                f"MongoDB: expected original status {W7_ORIGINAL_STATUS}, "
                f"found {original.get('order_status')}"
            )

        start = perf_counter_ns()

        result = orders.update_one(
            {
                "_id": W7_ORDER_ID,
                "order_status": W7_ORIGINAL_STATUS,
            },
            {"$set": {"order_status": W7_TEMPORARY_STATUS}},
        )

        if result.matched_count != 1 or result.modified_count != 1:
            raise AssertionError("MongoDB: expected exactly one modified order")

        elapsed_ns = perf_counter_ns() - start

        return elapsed_ns

    finally:
        try:
            orders.update_one(
                {
                    "_id": W7_ORDER_ID,
                    "order_status": W7_TEMPORARY_STATUS,
                },
                {"$set": {"order_status": W7_ORIGINAL_STATUS}},
            )

            restored = orders.find_one(
                {"_id": W7_ORDER_ID},
                {"order_status": 1},
            )

            if (
                restored is None
                or restored.get("order_status") != W7_ORIGINAL_STATUS
            ):
                raise AssertionError(
                    "MongoDB: original status was not restored"
                )
        finally:
            if own_client:
                client.close()