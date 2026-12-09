
from pathlib import Path
import sys
import time

import pandas as pd
import psycopg2
from psycopg2 import sql
from psycopg2.extras import execute_values

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

from config import COCKROACH_CONFIG

RAW_DATA_DIR = PROJECT_ROOT / "datasets" / "raw"
CHUNK_SIZE = 10_000
INSERT_PAGE_SIZE = 1_000

TABLES = {
    "customers": [
        "customer_id",
        "customer_unique_id",
        "customer_zip_code_prefix",
        "customer_city",
        "customer_state",
    ],
    "sellers": [
        "seller_id",
        "seller_zip_code_prefix",
        "seller_city",
        "seller_state",
    ],
    "products": [
        "product_id",
        "product_category_name",
        "product_name_lenght",
        "product_description_lenght",
        "product_photos_qty",
        "product_weight_g",
        "product_length_cm",
        "product_height_cm",
        "product_width_cm",
    ],
    "category_translations": [
        "product_category_name",
        "product_category_name_english",
    ],
    "orders": [
        "order_id",
        "customer_id",
        "order_status",
        "order_purchase_timestamp",
        "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ],
    "order_items": [
        "order_id",
        "order_item_id",
        "product_id",
        "seller_id",
        "shipping_limit_date",
        "price",
        "freight_value",
    ],
    "order_payments": [
        "order_id",
        "payment_sequential",
        "payment_type",
        "payment_installments",
        "payment_value",
    ],
    "order_reviews": [
        "review_id",
        "order_id",
        "review_score",
        "review_comment_title",
        "review_comment_message",
        "review_creation_date",
        "review_answer_timestamp",
    ],
    "geolocation": [
        "geolocation_record_id",
        "geolocation_zip_code_prefix",
        "geolocation_lat",
        "geolocation_lng",
        "geolocation_city",
        "geolocation_state",
    ],
}

CSV_FILES = {
    "customers": "olist_customers_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "products": "olist_products_dataset.csv",
    "category_translations": "product_category_name_translation.csv",
    "orders": "olist_orders_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "order_payments": "olist_order_payments_dataset.csv",
    "order_reviews": "olist_order_reviews_dataset.csv",
    "geolocation": "olist_geolocation_dataset.csv",
}

INTEGER_COLUMNS = {
    "customers": ["customer_zip_code_prefix"],
    "sellers": ["seller_zip_code_prefix"],
    "products": [
        "product_name_lenght",
        "product_description_lenght",
        "product_photos_qty",
        "product_weight_g",
        "product_length_cm",
        "product_height_cm",
        "product_width_cm",
    ],
    "order_items": ["order_item_id"],
    "order_payments": [
        "payment_sequential",
        "payment_installments",
    ],
    "order_reviews": ["review_score"],
    "geolocation": ["geolocation_zip_code_prefix"],
}


def validate_integer_columns(table_name, chunk):
    """Validate integer-valued columns without losing missing values."""
    for column in INTEGER_COLUMNS.get(table_name, []):
        values = pd.to_numeric(chunk[column], errors="raise")
        non_null = values.dropna()

        if not (non_null % 1 == 0).all():
            raise ValueError(
                f"Non-integer value found in {table_name}.{column}"
            )

        chunk[column] = values.astype("Int64")


def check_empty_tables(cursor):
    """Prevent accidental duplicate loading."""
    populated = []

    for table_name in TABLES:
        query = sql.SQL(
            "SELECT EXISTS (SELECT 1 FROM {} LIMIT 1)"
        ).format(sql.Identifier(table_name))

        cursor.execute(query)

        if cursor.fetchone()[0]:
            populated.append(table_name)

    if populated:
        raise RuntimeError(
            "These CockroachDB tables already contain data: "
            + ", ".join(populated)
            + ". No data was loaded. Reset the target tables "
              "intentionally before running the loader again."
        )


def insert_chunk(cursor, table_name, chunk):
    """Insert one chunk using parameterized multi-row INSERT."""
    columns = TABLES[table_name]

    insert_statement = sql.SQL(
        "INSERT INTO {} ({}) VALUES %s"
    ).format(
        sql.Identifier(table_name),
        sql.SQL(", ").join(
            sql.Identifier(column) for column in columns
        ),
    )

    # Convert pandas missing values to Python None for SQL NULL.
    clean_chunk = chunk.astype(object).where(
        pd.notna(chunk),
        None,
    )

    rows = list(
        clean_chunk.itertuples(index=False, name=None)
    )

    execute_values(
        cursor,
        insert_statement.as_string(cursor.connection),
        rows,
        page_size=INSERT_PAGE_SIZE,
    )


def load_table(connection, table_name, csv_filename):
    csv_path = RAW_DATA_DIR / csv_filename

    if not csv_path.exists():
        raise FileNotFoundError(f"CSV file not found: {csv_path}")

    print(f"\nLoading {table_name} from {csv_filename}...")
    start_time = time.perf_counter()

    total_rows = 0
    geolocation_start_id = 1

    try:
        for chunk in pd.read_csv(
            csv_path,
            chunksize=CHUNK_SIZE,
            low_memory=False,
        ):
            if table_name == "geolocation":
                row_count = len(chunk)

                chunk.insert(
                    0,
                    "geolocation_record_id",
                    range(
                        geolocation_start_id,
                        geolocation_start_id + row_count,
                    ),
                )

                geolocation_start_id += row_count

            validate_integer_columns(table_name, chunk)

            chunk = chunk[TABLES[table_name]]

            with connection.cursor() as cursor:
                insert_chunk(cursor, table_name, chunk)

            # Commit each chunk to keep transactions bounded.
            connection.commit()

            total_rows += len(chunk)

            print(
                f"  Committed {total_rows:,} rows...",
                end="\r",
                flush=True,
            )

    except Exception:
        connection.rollback()
        raise

    elapsed = time.perf_counter() - start_time

    print(
        f"  {table_name}: {total_rows:,} rows "
        f"in {elapsed:.2f} seconds"
    )

    return total_rows, elapsed


def validate_loaded_data(connection, expected):
    """Compare actual table counts with the loaded source counts."""
    print("\n========== ROW COUNT VALIDATION ==========")

    actual = {}

    with connection.cursor() as cursor:
        for table_name in TABLES:
            cursor.execute(
                sql.SQL("SELECT COUNT(*) FROM {}").format(
                    sql.Identifier(table_name)
                )
            )

            actual[table_name] = cursor.fetchone()[0]

    passed = True

    for table_name in TABLES:
        expected_count = expected[table_name]
        actual_count = actual[table_name]
        matches = expected_count == actual_count

        print(
            f"{table_name}: "
            f"{'PASS' if matches else 'FAIL'} | "
            f"Expected: {expected_count:,} | "
            f"Actual: {actual_count:,}"
        )

        if not matches:
            passed = False

    if not passed:
        raise RuntimeError(
            "CockroachDB row count validation failed."
        )

    print("\nAll nine table counts match.")


def main():
    print("=" * 60)
    print("PolyDB-Benchmark - CockroachDB Olist Data Loader")
    print("=" * 60)
    print(f"Dataset directory: {RAW_DATA_DIR}")
    print(f"CSV chunk size: {CHUNK_SIZE:,}")
    print(f"Insert page size: {INSERT_PAGE_SIZE:,}")

    connection = None

    try:
        connection = psycopg2.connect(**COCKROACH_CONFIG)
        connection.autocommit = False

        with connection.cursor() as cursor:
            check_empty_tables(cursor)

        print("\nAll target tables are empty. Starting load.")

        expected = {}
        total_rows = 0
        total_start = time.perf_counter()

        for table_name, csv_filename in CSV_FILES.items():
            rows, _ = load_table(
                connection,
                table_name,
                csv_filename,
            )

            expected[table_name] = rows
            total_rows += rows

        total_elapsed = time.perf_counter() - total_start

        validate_loaded_data(connection, expected)

        print("\n" + "=" * 60)
        print("COCKROACHDB DATA LOAD COMPLETED")
        print("=" * 60)
        print(f"Total rows loaded: {total_rows:,}")
        print(f"Total elapsed time: {total_elapsed:.2f} seconds")

    except Exception:
        if connection is not None:
            connection.rollback()

        print("\nERROR: CockroachDB data loading failed.")
        print(
            "Previously committed chunks may remain in the database. "
            "Inspect the target tables before attempting recovery."
        )
        raise

    finally:
        if connection is not None:
            connection.close()


if __name__ == "__main__":
    main()
