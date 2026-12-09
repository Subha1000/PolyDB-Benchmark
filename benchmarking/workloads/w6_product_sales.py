"""W6: Aggregate product sales and freight by product category."""

from benchmarking.connections import (
    connect_postgres,
    connect_cockroach,
    connect_mongodb,
)
from benchmarking.workloads.inputs import W6_EXPECTED_TOP10


def _fetch_relational_product_sales(connection):
    """Calculate category-level sales using relational joins."""
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT
                COALESCE(
                    t.product_category_name_english,
                    p.product_category_name,
                    'unknown'
                ) AS category,
                COUNT(*) AS item_count,
                SUM(oi.price) AS total_sales,
                SUM(oi.freight_value) AS total_freight
            FROM order_items AS oi
            INNER JOIN products AS p
                ON oi.product_id = p.product_id
            LEFT JOIN category_translations AS t
                ON p.product_category_name = t.product_category_name
            GROUP BY
                COALESCE(
                    t.product_category_name_english,
                    p.product_category_name,
                    'unknown'
                )
            ORDER BY
                total_sales DESC,
                category ASC
            """
        )
        return cursor.fetchall()


def postgres_w6(connection=None):
    """Run W6 against PostgreSQL."""
    own_connection = connection is None

    if own_connection:
        connection = connect_postgres()

    try:
        return _fetch_relational_product_sales(connection)
    finally:
        if own_connection:
            connection.close()


def cockroach_w6(connection=None):
    """Run W6 against CockroachDB."""
    own_connection = connection is None

    if own_connection:
        connection = connect_cockroach()

    try:
        return _fetch_relational_product_sales(connection)
    finally:
        if own_connection:
            connection.close()



def mongodb_w6(db=None):
    """Aggregate embedded order items using optimized category lookups."""
    own_client = db is None

    if own_client:
        client, db = connect_mongodb()

    try:
        pipeline = [
            {"$unwind": "$order_items"},
            {
                "$lookup": {
                    "from": "products",
                    "localField": "order_items.product_id",
                    "foreignField": "_id",
                    "as": "product",
                }
            },
            {"$unwind": "$product"},
            {
                "$group": {
                    "_id": "$product.product_category_name",
                    "item_count": {"$sum": 1},
                    "total_sales": {"$sum": "$order_items.price"},
                    "total_freight": {
                        "$sum": "$order_items.freight_value"
                    },
                }
            },
            {
                "$lookup": {
                    "from": "category_translations",
                    "localField": "_id",
                    "foreignField": "_id",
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
                "$project": {
                    "_id": {
                        "$ifNull": [
                            "$translation.product_category_name_english",
                            {"$ifNull": ["$_id", "unknown"]},
                        ]
                    },
                    "item_count": 1,
                    "total_sales": 1,
                    "total_freight": 1,
                }
            },
            {"$sort": {"total_sales": -1, "_id": 1}},
        ]

        return list(db.orders.aggregate(pipeline))
    finally:
        if own_client:
            client.close()


def validate_w6_result(result, database_name):
    """Validate the top 10 category results against known expected values."""
    actual_top10 = []

    for row in result[:10]:
        if database_name == "MongoDB":
            category = row["_id"]
            item_count = row["item_count"]
            total_sales = float(row["total_sales"])
            total_freight = float(row["total_freight"])
        else:
            category = row[0]
            item_count = row[1]
            total_sales = float(row[2])
            total_freight = float(row[3])

        actual_top10.append(
            (category, item_count, total_sales, total_freight)
        )

    if len(actual_top10) != len(W6_EXPECTED_TOP10):
        raise AssertionError(
            f"{database_name}: expected 10 categories, "
            f"received {len(actual_top10)}"
        )

    for actual, expected in zip(actual_top10, W6_EXPECTED_TOP10):
        category, count, sales, freight = actual
        exp_category, exp_count, exp_sales, exp_freight = expected

        if category != exp_category or count != exp_count:
            raise AssertionError(
                f"{database_name}: category/count mismatch. "
                f"Expected {expected}, received {actual}"
            )

        if abs(sales - exp_sales) > 0.01:
            raise AssertionError(
                f"{database_name}: sales mismatch for {category}. "
                f"Expected {exp_sales:.2f}, received {sales:.2f}"
            )

        if abs(freight - exp_freight) > 0.01:
            raise AssertionError(
                f"{database_name}: freight mismatch for {category}. "
                f"Expected {exp_freight:.2f}, received {freight:.2f}"
            )

    return True