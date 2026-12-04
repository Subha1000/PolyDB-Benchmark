"""Count how often each review_id occurs.

Run from the PolyDB-Benchmark project root:
    python exploratory_data_analysis/04_analyze_review_id_frequency.py
"""
from pathlib import Path
import pandas as pd

FILE = Path("datasets/raw/olist_order_reviews_dataset.csv")

def main():
    df = pd.read_csv(FILE, usecols=["review_id", "order_id"])
    counts = df.groupby("review_id").size()
    duplicate_counts = counts[counts > 1]

    print("\\n========== REVIEW ID FREQUENCY ==========")
    print("Review IDs occurring once:", (counts == 1).sum())
    print("Review IDs occurring twice:", (counts == 2).sum())
    print("Review IDs occurring more than twice:", (counts > 2).sum())
    print("Maximum occurrences of one review ID:", counts.max())

    print("\\n========== DUPLICATE FREQUENCY DISTRIBUTION ==========")
    print(duplicate_counts.value_counts().sort_index().to_string())

    print("\\n========== VALIDATION ==========")
    print("Total review records:", len(df))
    print("Total unique review IDs:", df["review_id"].nunique())
    print("Total excess records:", len(df) - df["review_id"].nunique())

if __name__ == "__main__":
    main()
