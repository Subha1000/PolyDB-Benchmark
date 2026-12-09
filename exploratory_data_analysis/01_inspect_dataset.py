"""Inspect all Olist CSV files: row counts, columns, dtypes, and missing values.

Run from the PolyDB-Benchmark project root:
    python exploratory_data_analysis/01_inspect_dataset.py
"""
from pathlib import Path
import pandas as pd

DATA_DIR = Path("datasets/raw")

FILES = [
    "olist_customers_dataset.csv",
    "olist_geolocation_dataset.csv",
    "olist_order_items_dataset.csv",
    "olist_order_payments_dataset.csv",
    "olist_order_reviews_dataset.csv",
    "olist_orders_dataset.csv",
    "olist_products_dataset.csv",
    "olist_sellers_dataset.csv",
    "product_category_name_translation.csv",
]

def main():
    if not DATA_DIR.exists():
        raise FileNotFoundError(f"Dataset directory not found: {DATA_DIR.resolve()}")

    total_rows = 0
    print("\\n========== OLIST DATASET OVERVIEW ==========")

    for filename in FILES:
        path = DATA_DIR / filename
        if not path.exists():
            print(f"\\nMISSING FILE: {path}")
            continue

        row_count = 0
        columns = None
        dtypes = None
        missing = None

        for chunk in pd.read_csv(path, chunksize=100_000):
            if columns is None:
                columns = list(chunk.columns)
                dtypes = chunk.dtypes.astype(str).to_dict()
                missing = pd.Series(0, index=columns, dtype="int64")
            row_count += len(chunk)
            missing = missing.add(chunk.isna().sum(), fill_value=0)

        total_rows += row_count
        print(f"\\n--- {filename} ---")
        print(f"Rows: {row_count:,}")
        print(f"Columns ({len(columns)}): {columns}")
        print("Data types:")
        for column, dtype in dtypes.items():
            print(f"  {column}: {dtype}")
        nonzero_missing = missing[missing > 0].astype(int)
        print("Missing values:")
        print(nonzero_missing.to_string() if not nonzero_missing.empty else "  None")

    print(f"\\nTotal records across all CSV files: {total_rows:,}")

if __name__ == "__main__":
    main()
