"""Validate (review_id, order_id) as the reviews composite primary key.

Run from the PolyDB-Benchmark project root:
    python exploratory_data_analysis/05_validate_review_composite_key.py
"""
from pathlib import Path
import pandas as pd

FILE = Path("datasets/raw/olist_order_reviews_dataset.csv")

def main():
    df = pd.read_csv(FILE, usecols=["review_id", "order_id"])
    duplicate_pairs = df.duplicated(
        subset=["review_id", "order_id"],
        keep=False,
    )
    unique_pairs = df[["review_id", "order_id"]].drop_duplicates().shape[0]
    duplicate_pair_count = (
        df.loc[duplicate_pairs, ["review_id", "order_id"]]
        .drop_duplicates()
        .shape[0]
    )

    print("\\n========== COMPOSITE PRIMARY KEY VALIDATION ==========")
    print("Total review records:", len(df))
    print("Unique review_id + order_id combinations:", unique_pairs)
    print("Rows involved in duplicate combinations:", duplicate_pairs.sum())
    print("Duplicate combinations:", duplicate_pair_count)

    print("\\n========== RESULT ==========")
    if not duplicate_pairs.any():
        print("PASS: (review_id, order_id) is a valid composite primary key.")
    else:
        print("CHECK: Composite key contains duplicate combinations.")

if __name__ == "__main__":
    main()
