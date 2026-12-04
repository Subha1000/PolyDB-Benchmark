
from io import StringIO
from pathlib import Path
import time

import pandas as pd
import psycopg2
from psycopg2 import sql

PROJECT_ROOT = Path(__file__).resolve().parents[2]

import sys
sys.path.insert(0, str(PROJECT_ROOT))

from config import POSTGRES_CONFIG

RAW_DATA_DIR = PROJECT_ROOT / "datasets" / "raw"
CHUNK_SIZE = 10_000

# Each table is loaded in foreign-key-safe order.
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
    """Convert integer-valued columns without losing missing values."""
    for column in INTEGER_COLUMNS.get(table_name, []):
        values = pd.to_numeric(chunk[column], errors="raise")
        non_null = values.dropna()

        if not (non_null % 1 == 0).all():
            raise ValueError(
                f"Non-integer value found in {table_name}.{column}"
            )

        chunk[column] = values.astype("Int64")


def check_empty_tables(cursor):
    """Prevent accidental duplicate loading into populated tables."""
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
            "These tables already contain data: "
            + ", ".join(populated)
            + ". No data was loaded. Clear the tables intentionally "
              "before running the loader again."
        )


def copy_chunk(cursor, table_name, chunk):
    """Bulk-load one DataFrame chunk using PostgreSQL COPY."""
    columns = TABLES[table_name]

    copy_statement = sql.SQL(
        r"COPY {} ({}) FROM STDIN WITH (FORMAT CSV, NULL '\N')"
    ).format(
        sql.Identifier(table_name),
        sql.SQL(", ").join(
            sql.Identifier(column) for column in columns
        ),
    ).as_string(cursor.connection)

    buffer = StringIO()

    chunk.to_csv(
        buffer,
        index=False,
        header=False,
        na_rep=r"\N",
        lineterminator="\n",
    )

    buffer.seek(0)
    cursor.copy_expert(copy_statement, buffer)


def load_table(cursor, table_name, csv_filename):
    csv_path = RAW_DATA_DIR / csv_filename

    if not csv_path.exists():
        raise FileNotFoundError(f"CSV file not found: {csv_path}")

    print(f"\nLoading {table_name} from {csv_filename}...")
    start_time = time.perf_counter()

    total_rows = 0
    geolocation_start_id = 1

    for chunk in pd.read_csv(
        csv_path,
        chunksize=CHUNK_SIZE,
        low_memory=False,
    ):
        if table_name == "geolocation":
            # Stable, deterministic IDs based on source CSV row order.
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

        # Ensure columns match the target SQL table exactly.
        chunk = chunk[TABLES[table_name]]

        copy_chunk(cursor, table_name, chunk)

        total_rows += len(chunk)

        print(
            f"  Loaded {total_rows:,} rows...",
            end="\r",
            flush=True,
        )

    elapsed = time.perf_counter() - start_time

    print(
        f"  {table_name}: {total_rows:,} rows "
        f"in {elapsed:.2f} seconds"
    )

    return total_rows, elapsed


def main():
    print("=" * 60)
    print("PolyDB-Benchmark - PostgreSQL Olist Data Loader")
    print("=" * 60)
    print(f"Dataset directory: {RAW_DATA_DIR}")
    print(f"Chunk size: {CHUNK_SIZE:,}")

    connection = None

    try:
        connection = psycopg2.connect(**POSTGRES_CONFIG)
        connection.autocommit = False

        with connection.cursor() as cursor:
            check_empty_tables(cursor)

            total_rows = 0
            total_start = time.perf_counter()

            for table_name, csv_filename in CSV_FILES.items():
                rows, _ = load_table(
                    cursor,
                    table_name,
                    csv_filename,
                )
                total_rows += rows

            total_elapsed = time.perf_counter() - total_start

        connection.commit()

        print("\n" + "=" * 60)
        print("POSTGRESQL DATA LOAD COMPLETED")
        print("=" * 60)
        print(f"Total rows loaded: {total_rows:,}")
        print(f"Total elapsed time: {total_elapsed:.2f} seconds")

    except Exception:
        if connection is not None:
            connection.rollback()

        print("\nERROR: Data loading failed.")
        print("The transaction was rolled back.")
        raise

    finally:
        if connection is not None:
            connection.close()


if __name__ == "__main__":
    main()
