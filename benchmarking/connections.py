"""Database connection helpers for PolyDB-Benchmark."""

import psycopg2
from pymongo import MongoClient

from config import POSTGRES_CONFIG, MONGO_CONFIG, COCKROACH_CONFIG


def connect_postgres():
    """Create a PostgreSQL connection."""
    return psycopg2.connect(**POSTGRES_CONFIG)


def connect_cockroach():
    """Create a CockroachDB connection."""
    return psycopg2.connect(**COCKROACH_CONFIG)


def connect_mongodb():
    """Create a MongoDB client and return the benchmark database."""
    client = MongoClient(
        host=MONGO_CONFIG["host"],
        port=MONGO_CONFIG["port"],
        username=MONGO_CONFIG["username"],
        password=MONGO_CONFIG["password"],
        authSource=MONGO_CONFIG["authSource"],
    )

    return client, client["benchmark_db"]