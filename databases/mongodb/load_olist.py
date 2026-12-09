
from pathlib import Path
import sys
import time

import pandas as pd
from pymongo import MongoClient, UpdateOne

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

from config import MONGO_CONFIG

RAW_DATA_DIR = PROJECT_ROOT / "datasets" / "raw"
DATABASE_NAME = "benchmark_db"
CHUNK_SIZE = 10_000

# Source CSVs and their original columns.
TABLES = {
    "customers": [
        "customer_id", "customer_unique_id",
        "customer_zip_code_prefix", "customer_city",
        "customer_state",
    ],
    "sellers": [
        "seller_id", "seller_zip_code_prefix",
        "seller_city", "seller_state",
    ],
    "products": [
        "product_id", "product_category_name",
        "product_name_lenght", "product_description_lenght",
        "product_photos_qty", "product_weight_g",
        "product_length_cm", "product_height_cm",
        "product_width_cm",
    ],
    "category_translations": [
        "product_category_name",
        "product_category_name_english",
    ],
    "orders": [
        "order_id", "customer_id", "order_status",
        "order_purchase_timestamp", "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ],
    "order_items": [
        "order_id", "order_item_id", "product_id",
        "seller_id", "shipping_limit_date",
        "price", "freight_value",
    ],
    "order_payments": [
        "order_id", "payment_sequential",
        "payment_type", "payment_installments",
        "payment_value",
    ],
    "order_reviews": [
        "review_id", "order_id", "review_score",
        "review_comment_title", "review_comment_message",
        "review_creation_date", "review_answer_timestamp",
    ],
    "geolocation": [
        "geolocation_record_id",
        "geolocation_zip_code_prefix",
        "geolocation_lat", "geolocation_lng",
        "geolocation_city", "geolocation_state",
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
        "product_name_lenght", "product_description_lenght",
        "product_photos_qty", "product_weight_g",
        "product_length_cm", "product_height_cm",
        "product_width_cm",
    ],
    "order_items": ["order_item_id"],
    "order_payments": [
        "payment_sequential", "payment_installments",
    ],
    "order_reviews": ["review_score"],
    "geolocation": ["geolocation_zip_code_prefix"],
}

# Seven MongoDB collections represent the nine source tables.
COLLECTION_NAMES = [
    "customers",
    "sellers",
    "products",
    "category_translations",
    "orders",
    "reviews",
    "geolocation",
]


def validate_integer_columns(table_name, chunk):
    """Validate integer-valued fields without losing missing values."""
    for column in INTEGER_COLUMNS.get(table_name, []):
        values = pd.to_numeric(chunk[column], errors="raise")
        non_null = values.dropna()

        if not (non_null % 1 == 0).all():
            raise ValueError(
                f"Non-integer value in {table_name}.{column}"
            )

        chunk[column] = values.astype("Int64")


def clean_value(value):
    """Convert pandas/NumPy values to MongoDB-compatible Python values."""
    if pd.isna(value):
        return None

    if hasattr(value, "item"):
        value = value.item()

    if isinstance(value, float) and value.is_integer():
        return int(value)

    return value


def dataframe_records(chunk, columns):
    """Convert a DataFrame chunk into clean document dictionaries."""
    records = []

    for row in chunk[columns].to_dict(orient="records"):
        records.append({
            key: clean_value(value)
            for key, value in row.items()
        })

    return records


def check_empty_collections(db):
    """Prevent accidental duplicate loading."""
    populated = []

    for name in COLLECTION_NAMES:
        if name in db.list_collection_names():
            if db[name].count_documents({}, limit=1) > 0:
                populated.append(name)

    if populated:
        raise RuntimeError(
            "These MongoDB collections already contain documents: "
            + ", ".join(populated)
            + ". No data was loaded. Clear them intentionally "
              "before running the loader again."
        )


def create_indexes(db):
    """Create indexes corresponding to the benchmark query design."""
    db.customers.create_index(
        "customer_id", unique=True, name="uq_customer_id"
    )
    db.sellers.create_index(
        "seller_id", unique=True, name="uq_seller_id"
    )
    db.products.create_index(
        "product_id", unique=True, name="uq_product_id"
    )
    db.category_translations.create_index(
        "product_category_name",
        unique=True,
        name="uq_category_name",
    )
    db.orders.create_index(
        "customer_id", name="idx_orders_customer_id"
    )
    db.orders.create_index(
        "order_purchase_timestamp",
        name="idx_orders_purchase_timestamp",
    )
    db.orders.create_index(
        "order_items.product_id",
        name="idx_order_items_product_id",
    )
    db.orders.create_index(
        "order_items.seller_id",
        name="idx_order_items_seller_id",
    )
    db.reviews.create_index(
        [("review_id", 1), ("order_id", 1)],
        unique=True,
        name="uq_review_order",
    )
    db.reviews.create_index(
        "order_id", name="idx_reviews_order_id"
    )
    db.geolocation.create_index(
        "geolocation_zip_code_prefix",
        name="idx_geolocation_zip_prefix",
    )


def load_simple_collection(db, collection_name, csv_filename, target_collection=None):
    """Load a source table as one document per row."""
    csv_path = RAW_DATA_DIR / csv_filename

    if not csv_path.exists():
        raise FileNotFoundError(csv_path)

    collection = db[target_collection or collection_name]
    columns = TABLES[collection_name]

    print(f"\nLoading {collection_name}...")
    start = time.perf_counter()
    total_rows = 0

    geolocation_id = 1

    for chunk in pd.read_csv(
        csv_path, chunksize=CHUNK_SIZE, low_memory=False
    ):
        if collection_name == "geolocation":
            row_count = len(chunk)
            chunk.insert(
                0,
                "geolocation_record_id",
                range(geolocation_id, geolocation_id + row_count),
            )
            geolocation_id += row_count

        validate_integer_columns(collection_name, chunk)
        documents = dataframe_records(chunk, columns)

        if collection_name == "geolocation":
            for document in documents:
                document["_id"] = document["geolocation_record_id"]

        elif collection_name == "customers":
            for document in documents:
                document["_id"] = document["customer_id"]

        elif collection_name == "sellers":
            for document in documents:
                document["_id"] = document["seller_id"]

        elif collection_name == "products":
            for document in documents:
                document["_id"] = document["product_id"]

        elif collection_name == "category_translations":
            for document in documents:
                document["_id"] = document["product_category_name"]

        if documents:
            collection.insert_many(documents, ordered=True)

        total_rows += len(documents)
        print(f"  Inserted {total_rows:,} documents...", end="\r")

    elapsed = time.perf_counter() - start
    print(
        f"  {collection_name}: {total_rows:,} documents "
        f"in {elapsed:.2f} seconds"
    )

    return total_rows, elapsed


def load_orders(db):
    """Load one order document with initially empty embedded arrays."""
    csv_path = RAW_DATA_DIR / CSV_FILES["orders"]

    print("\nLoading orders...")
    start = time.perf_counter()
    total_rows = 0

    for chunk in pd.read_csv(
        csv_path, chunksize=CHUNK_SIZE, low_memory=False
    ):
        documents = dataframe_records(
            chunk, TABLES["orders"]
        )

        for document in documents:
            document["_id"] = document["order_id"]
            document["order_items"] = []
            document["payments"] = []

        if documents:
            db.orders.insert_many(documents, ordered=True)

        total_rows += len(documents)
        print(f"  Inserted {total_rows:,} orders...", end="\r")

    elapsed = time.perf_counter() - start
    print(
        f"  orders: {total_rows:,} documents "
        f"in {elapsed:.2f} seconds"
    )

    return total_rows, elapsed


def embed_child_records(db, table_name, array_field):
    """Append child CSV records to their parent order documents."""
    csv_path = RAW_DATA_DIR / CSV_FILES[table_name]

    print(f"\nEmbedding {table_name} into orders...")
    start = time.perf_counter()
    total_rows = 0

    for chunk in pd.read_csv(
        csv_path, chunksize=CHUNK_SIZE, low_memory=False
    ):
        validate_integer_columns(table_name, chunk)

        grouped = {}

        for record in dataframe_records(
            chunk, TABLES[table_name]
        ):
            order_id = record.pop("order_id")
            grouped.setdefault(order_id, []).append(record)

        operations = [
            UpdateOne(
                {"_id": order_id},
                {"$push": {array_field: {"$each": records}}},
            )
            for order_id, records in grouped.items()
        ]

        if operations:
            result = db.orders.bulk_write(
                operations, ordered=False
            )

            if result.matched_count != len(operations):
                raise RuntimeError(
                    f"{table_name}: expected to match "
                    f"{len(operations)} orders, matched "
                    f"{result.matched_count}"
                )

        total_rows += len(chunk)
        print(f"  Embedded {total_rows:,} records...", end="\r")

    elapsed = time.perf_counter() - start
    print(
        f"  {table_name}: {total_rows:,} embedded records "
        f"in {elapsed:.2f} seconds"
    )

    return total_rows, elapsed


def validate_loaded_data(db, expected):
    """Compare MongoDB document and embedded-record counts to CSV counts."""
    print("\n========== DATA VALIDATION ==========")

    actual = {
        "customers": db.customers.count_documents({}),
        "sellers": db.sellers.count_documents({}),
        "products": db.products.count_documents({}),
        "category_translations": (
            db.category_translations.count_documents({})
        ),
        "orders": db.orders.count_documents({}),
        "reviews": db.reviews.count_documents({}),
        "geolocation": db.geolocation.count_documents({}),
    }

    for name, count in actual.items():
        print(
            f"{name}: expected {expected[name]:,}, "
            f"actual {count:,} "
            f"{'PASS' if expected[name] == count else 'FAIL'}"
        )

    pipeline = [
        {
            "$group": {
                "_id": None,
                "order_items": {
                    "$sum": {"$size": "$order_items"}
                },
                "payments": {
                    "$sum": {"$size": "$payments"}
                },
            }
        }
    ]

    embedded = list(db.orders.aggregate(pipeline))

    embedded_counts = (
        embedded[0]
        if embedded
        else {"order_items": 0, "payments": 0}
    )

    for name in ("order_items", "order_payments"):
        field = (
            "order_items" if name == "order_items" else "payments"
        )
        count = embedded_counts[field]

        print(
            f"{name}: expected {expected[name]:,}, "
            f"actual {count:,} "
            f"{'PASS' if expected[name] == count else 'FAIL'}"
        )

        if expected[name] != count:
            raise RuntimeError(f"Validation failed for {name}")

    for name, count in actual.items():
        if expected[name] != count:
            raise RuntimeError(f"Validation failed for {name}")

    print("\nAll collection and embedded-record counts passed.")


def main():
    print("=" * 60)
    print("PolyDB-Benchmark - MongoDB Olist Data Loader")
    print("=" * 60)
    print(f"Dataset directory: {RAW_DATA_DIR}")
    print(f"Database: {DATABASE_NAME}")
    print(f"Chunk size: {CHUNK_SIZE:,}")

    client = MongoClient(
        **MONGO_CONFIG,
        serverSelectionTimeoutMS=5000,
    )

    try:
        client.admin.command("ping")
        db = client[DATABASE_NAME]

        check_empty_collections(db)
        create_indexes(db)

        expected = {}
        total_start = time.perf_counter()

        # Load independent collections first.
        for name in (
            "customers",
            "sellers",
            "products",
            "category_translations",
        ):
            rows, _ = load_simple_collection(
                db, name, CSV_FILES[name]
            )
            expected[name] = rows

        # Load parent orders before embedding child records.
        rows, _ = load_orders(db)
        expected["orders"] = rows

        rows, _ = embed_child_records(
            db, "order_items", "order_items"
        )
        expected["order_items"] = rows

        rows, _ = embed_child_records(
            db, "order_payments", "payments"
        )
        expected["order_payments"] = rows

        # Load reviews into the intended reviews collection.
        rows, _ = load_simple_collection(
            db,
            "order_reviews",
            CSV_FILES["order_reviews"],
            target_collection="reviews",
        )
        expected["reviews"] = rows

        # Load every geolocation source row.
        rows, _ = load_simple_collection(
            db,
            "geolocation",
            CSV_FILES["geolocation"],
        )
        expected["geolocation"] = rows

        total_elapsed = time.perf_counter() - total_start

        validate_loaded_data(db, expected)

        print("\n" + "=" * 60)
        print("MONGODB DATA LOAD COMPLETED")
        print("=" * 60)
        print(f"Total source records: {sum(expected.values()):,}")
        print(f"Total elapsed time: {total_elapsed:.2f} seconds")
        print("\nMongoDB database statistics:")
        print(db.command("dbStats")["collections"], "collections")
        print(f"{db.command('dbStats')['objects']:,} top-level documents")

    finally:
        client.close()


if __name__ == "__main__":
    main()
