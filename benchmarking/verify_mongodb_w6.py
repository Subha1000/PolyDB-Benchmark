
import sys
from pathlib import Path
from pprint import pprint

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from pymongo import MongoClient
from config import MONGO_CONFIG


def main():
    client = MongoClient(
        host=MONGO_CONFIG["host"],
        port=MONGO_CONFIG["port"],
        username=MONGO_CONFIG["username"],
        password=MONGO_CONFIG["password"],
        authSource=MONGO_CONFIG["authSource"],
    )

    db = client["benchmark_db"]

    pipeline = [
        {"$unwind": "$order_items"},
        {
            "$lookup": {
                "from": "products",
                "localField": "order_items.product_id",
                "foreignField": "product_id",
                "as": "product",
            }
        },
        {"$unwind": "$product"},
        {
            "$lookup": {
                "from": "category_translations",
                "localField": "product.product_category_name",
                "foreignField": "product_category_name",
                "as": "translation",
            }
        },
        {
            "$unwind": {
                "path": "$translation",
                "preserveNullAndEmptyArrays": True,
            }
        },
        {
            "$group": {
                "_id": {
                    "$ifNull": [
                        "$translation.product_category_name_english",
                        {
                            "$ifNull": [
                                "$product.product_category_name",
                                "unknown",
                            ]
                        },
                    ]
                },
                "item_count": {"$sum": 1},
                "total_sales": {"$sum": "$order_items.price"},
                "total_freight": {
                    "$sum": "$order_items.freight_value"
                },
            }
        },
        {"$sort": {"total_sales": -1}},
        {"$limit": 10},
    ]

    try:
        db.command("ping")
        results = list(db.orders.aggregate(pipeline))

        print("MongoDB W6: Top 10 Product Categories")
        print("Category | Items | Sales | Freight")
        print("-" * 75)

        for row in results:
            print(
                f"{row['_id']} | "
                f"{row['item_count']} | "
                f"{row['total_sales']:.2f} | "
                f"{row['total_freight']:.2f}"
            )

        print(f"\nCategories returned: {len(results)}")

    finally:
        client.close()


if __name__ == "__main__":
    main()
