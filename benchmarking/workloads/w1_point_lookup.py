"""W1: Retrieve one customer by primary key in each database."""

from benchmarking.connections import (
    connect_postgres,
    connect_cockroach,
    connect_mongodb,
)
from benchmarking.workloads.inputs import W1_CUSTOMER_ID


def postgres_w1(connection=None):
    """Retrieve one customer from PostgreSQL."""
    own_connection = connection is None

    if own_connection:
        connection = connect_postgres()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT * FROM customers WHERE customer_id = %s",
                (W1_CUSTOMER_ID,),
            )
            return cursor.fetchone()
    finally:
        if own_connection:
            connection.close()


def cockroach_w1(connection=None):
    """Retrieve one customer from CockroachDB."""
    own_connection = connection is None

    if own_connection:
        connection = connect_cockroach()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT * FROM customers WHERE customer_id = %s",
                (W1_CUSTOMER_ID,),
            )
            return cursor.fetchone()
    finally:
        if own_connection:
            connection.close()


def mongodb_w1(db=None):
    """Retrieve one customer from MongoDB."""
    own_client = db is None

    if own_client:
        client, db = connect_mongodb()

    try:
        return db.customers.find_one({"_id": W1_CUSTOMER_ID})
    finally:
        if own_client:
            client.close()