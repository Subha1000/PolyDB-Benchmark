"""Validate category translations and ZIP-prefix coverage in geolocation.

Run from the PolyDB-Benchmark project root:
    python exploratory_data_analysis/06_validate_categories_and_geolocation.py
"""
from pathlib import Path
import pandas as pd

DATA_DIR = Path("datasets/raw")

def main():
    products = pd.read_csv(
        DATA_DIR / "olist_products_dataset.csv",
        usecols=["product_id", "product_category_name"],
    )
    translations = pd.read_csv(DATA_DIR / "product_category_name_translation.csv")
    customers = pd.read_csv(
        DATA_DIR / "olist_customers_dataset.csv",
        usecols=["customer_zip_code_prefix"],
    )
    sellers = pd.read_csv(
        DATA_DIR / "olist_sellers_dataset.csv",
        usecols=["seller_zip_code_prefix"],
    )
    geo = pd.read_csv(
        DATA_DIR / "olist_geolocation_dataset.csv",
        usecols=["geolocation_zip_code_prefix"],
    )

    print("\\n========== CATEGORY TRANSLATION VALIDATION ==========")
    print("Translation rows:", len(translations))
    print(
        "Unique Portuguese categories:",
        translations["product_category_name"].nunique(),
    )
    print(
        "Duplicate category keys:",
        translations.duplicated("product_category_name").sum(),
    )

    product_categories = set(products["product_category_name"].dropna().unique())
    translation_categories = set(
        translations["product_category_name"].dropna().unique()
    )
    unmatched = product_categories - translation_categories

    print("Distinct non-null product categories:", len(product_categories))
    print("Categories without translations:", len(unmatched))
    print("Unmatched category names:", sorted(unmatched))

    print("\\n========== GEOLOCATION VALIDATION ==========")
    geo_zips = set(geo["geolocation_zip_code_prefix"].dropna().unique())
    customer_zips = set(customers["customer_zip_code_prefix"].dropna().unique())
    seller_zips = set(sellers["seller_zip_code_prefix"].dropna().unique())

    print("Geolocation rows:", len(geo))
    print("Distinct geolocation ZIP prefixes:", len(geo_zips))
    print(
        "Duplicate ZIP-prefix rows:",
        geo.duplicated("geolocation_zip_code_prefix").sum(),
    )
    print(
        "Customer ZIP prefixes missing in geolocation:",
        len(customer_zips - geo_zips),
    )
    print(
        "Seller ZIP prefixes missing in geolocation:",
        len(seller_zips - geo_zips),
    )
    print("\\n========== VALIDATION COMPLETED ==========")

if __name__ == "__main__":
    main()
