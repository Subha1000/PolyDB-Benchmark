"""Validate natural/composite primary keys and known foreign-key relationships.

Run from the PolyDB-Benchmark project root:
    python exploratory_data_analysis/02_validate_primary_foreign_keys.py
"""
from pathlib import Path
import pandas as pd

DATA_DIR = Path("datasets/raw")

def read_columns(filename, columns):
    return pd.read_csv(DATA_DIR / filename, usecols=columns)

def report_key(label, df, columns):
    duplicate_rows = df.duplicated(subset=columns, keep=False).sum()
    unique_keys = df[columns].drop_duplicates().shape[0]
    status = "PASS" if duplicate_rows == 0 else "CHECK"
    print(
        f"{label}: {status} | Unique key combinations: {unique_keys:,} "
        f"| Rows involved in duplicates: {duplicate_rows:,}"
    )

def report_fk(label, child, child_column, parent, parent_column):
    child_values = set(child[child_column].dropna().unique())
    parent_values = set(parent[parent_column].dropna().unique())
    unmatched = child_values - parent_values
    status = "PASS" if not unmatched else "CHECK"
    print(f"{label}: {status} | Unmatched references: {len(unmatched):,}")

def main():
    customers = read_columns("olist_customers_dataset.csv", ["customer_id"])
    products = read_columns("olist_products_dataset.csv", ["product_id"])
    sellers = read_columns("olist_sellers_dataset.csv", ["seller_id"])
    orders = read_columns("olist_orders_dataset.csv", ["order_id", "customer_id"])
    items = read_columns(
        "olist_order_items_dataset.csv",
        ["order_id", "order_item_id", "product_id", "seller_id"],
    )
    payments = read_columns(
        "olist_order_payments_dataset.csv",
        ["order_id", "payment_sequential"],
    )
    reviews = read_columns(
        "olist_order_reviews_dataset.csv",
        ["review_id", "order_id"],
    )

    print("\\n========== PRIMARY KEY VALIDATION ==========")
    report_key("Customers", customers, ["customer_id"])
    report_key("Products", products, ["product_id"])
    report_key("Sellers", sellers, ["seller_id"])
    report_key("Orders", orders, ["order_id"])
    report_key("Order items", items, ["order_id", "order_item_id"])
    report_key("Payments", payments, ["order_id", "payment_sequential"])
    report_key("Reviews (review_id alone)", reviews, ["review_id"])
    report_key("Reviews (review_id + order_id)", reviews, ["review_id", "order_id"])

    print("\\n========== FOREIGN KEY VALIDATION ==========")
    report_fk("Orders -> Customers", orders, "customer_id", customers, "customer_id")
    report_fk("Order items -> Orders", items, "order_id", orders, "order_id")
    report_fk("Order items -> Products", items, "product_id", products, "product_id")
    report_fk("Order items -> Sellers", items, "seller_id", sellers, "seller_id")
    report_fk("Payments -> Orders", payments, "order_id", orders, "order_id")
    report_fk("Reviews -> Orders", reviews, "order_id", orders, "order_id")

if __name__ == "__main__":
    main()
