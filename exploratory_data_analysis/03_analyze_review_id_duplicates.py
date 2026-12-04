"""Analyze repeated review_id values without deleting or changing any records.

Run from the PolyDB-Benchmark project root:
    python exploratory_data_analysis/03_analyze_review_id_duplicates.py
"""
from pathlib import Path
import pandas as pd

FILE = Path("datasets/raw/olist_order_reviews_dataset.csv")

def main():
    df = pd.read_csv(FILE)
    duplicates = df[df.duplicated("review_id", keep=False)]

    print("\\n========== DUPLICATE REVIEW ANALYSIS ==========")
    print(f"Total review records: {len(df):,}")
    print(f"Unique review IDs: {df['review_id'].nunique():,}")
    print(f"Rows belonging to duplicate IDs: {len(duplicates):,}")
    print(f"Number of duplicated review IDs: {duplicates['review_id'].nunique():,}")

    print("\\n========== DUPLICATE ID PATTERNS ==========")
    orders_per_review = duplicates.groupby("review_id")["order_id"].nunique()
    print(f"Duplicate IDs linked to multiple orders: {(orders_per_review > 1).sum():,}")
    print(f"Duplicate IDs linked to one order: {(orders_per_review == 1).sum():,}")

    exact_duplicates = df.duplicated(keep=False).sum()
    print("\\n========== EXACT DUPLICATE ROWS ==========")
    print(f"Rows involved in exact duplicate records: {exact_duplicates:,}")

    print("\\n========== SAMPLE DUPLICATE RECORDS ==========")
    print(duplicates.sort_values("review_id").head(20).to_string(index=False))

    print("\\n========== ANALYSIS COMPLETED ==========")

if __name__ == "__main__":
    main()
