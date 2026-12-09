
import sys
from pathlib import Path

# Allow importing config.py from the project root
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import psycopg2
from pymongo import MongoClient

from config import (
    POSTGRES_CONFIG,
    MONGO_CONFIG,
    COCKROACH_CONFIG,
)


def test_postgres():
    print("\nTesting PostgreSQL...")
    connection = None

    try:
        connection = psycopg2.connect(**POSTGRES_CONFIG)

        with connection.cursor() as cursor:
            cursor.execute("SELECT version();")
            result = cursor.fetchone()

        print("SUCCESS: PostgreSQL connected.")
        print(f"Version: {result[0]}")

    except Exception as error:
        print(f"FAILED: PostgreSQL: {error}")

    finally:
        if connection:
            connection.close()


def test_mongodb():
    print("\nTesting MongoDB...")
    client = None

    try:
        client = MongoClient(
            host=MONGO_CONFIG["host"],
            port=MONGO_CONFIG["port"],
            username=MONGO_CONFIG["username"],
            password=MONGO_CONFIG["password"],
            authSource=MONGO_CONFIG["authSource"],
            serverSelectionTimeoutMS=5000,
        )

        result = client.admin.command("ping")
        version = client.server_info()["version"]

        print(f"SUCCESS: MongoDB connected. Ping: {result['ok']}")
        print(f"Version: {version}")

    except Exception as error:
        print(f"FAILED: MongoDB: {error}")

    finally:
        if client:
            client.close()


def test_cockroachdb():
    print("\nTesting CockroachDB...")
    connection = None

    try:
        connection = psycopg2.connect(**COCKROACH_CONFIG)

        with connection.cursor() as cursor:
            cursor.execute("SELECT version();")
            result = cursor.fetchone()

        print("SUCCESS: CockroachDB connected.")
        print(f"Version: {result[0]}")

    except Exception as error:
        print(f"FAILED: CockroachDB: {error}")

    finally:
        if connection:
            connection.close()


if __name__ == "__main__":
    test_postgres()
    test_mongodb()
    test_cockroachdb()
