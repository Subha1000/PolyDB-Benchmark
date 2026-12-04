\# PolyDB-Benchmark: Experimental Design



\## 1. Project Objective



Compare the performance and data-management characteristics

of three database models in the Big Data era.



\## 2. Database Systems



\- PostgreSQL 16: Traditional relational database

\- MongoDB 7: NoSQL document database

\- CockroachDB 24.3: NewSQL distributed SQL database



\## 3. Dataset



Synthetic e-commerce dataset:



| Entity | Pilot Records |

|---|---:|

| Customers | 10,000 |

| Products | 1,000 |

| Orders | 50,000 |

| Order Items | 150,000 |

| Payments | 50,000 |



Use the same logical records across all three databases.



\## 4. Data Models



\- PostgreSQL: Normalized relational schema.

\- MongoDB: Document-oriented schema with embedded order items.

\- CockroachDB: Relational schema equivalent to PostgreSQL.



\## 5. Benchmark Workloads



1\. Bulk data insertion

2\. Primary-key lookups

3\. Filtered queries

4\. Related-data retrieval

5\. Aggregation queries

6\. Update operations

7\. Mixed read/write workloads



\## 6. Performance Metrics



\- Average latency

\- P95 latency

\- P99 latency

\- Throughput (operations per second)

\- CPU utilization

\- Memory utilization

\- Storage consumption



\## 7. Experimental Methodology



\- Use equivalent logical datasets.

\- Use equivalent workload semantics.

\- Execute database benchmarks sequentially.

\- Perform warm-up operations.

\- Repeat each benchmark multiple times.

\- Record hardware and configuration details.

\- Report median results across repetitions.

\- Separate client-observed latency from database execution time.



\## 8. Limitations



\- CockroachDB uses a single-node local configuration.

\- Distributed fault tolerance is not evaluated.

\- Local Docker measurements do not represent cloud costs.

\- Database-specific data models may affect query performance.



\## Additional Referential Integrity Assessment



\### Product Category Translation



The category translation dataset contains 71 records and 71 unique Portuguese category names.



The products dataset contains 73 distinct non-null product categories. Two categories do not have corresponding translations:



\- pc\_gamer

\- portateis\_cozinha\_e\_preparadores\_de\_alimentos



The translation table's product\_category\_name column is therefore a valid primary key. The product-to-translation relationship will be treated as optional, and unmatched product categories will be preserved.



\### Geolocation Data Quality



The geolocation dataset contains 1,000,163 records but only 19,015 distinct ZIP code prefixes.



There are 981,148 rows associated with ZIP prefixes that occur more than once. Consequently, geolocation\_zip\_code\_prefix cannot serve as a primary key.



Additionally:

\- 157 distinct customer ZIP prefixes have no matching geolocation prefix.

\- 7 distinct seller ZIP prefixes have no matching geolocation prefix.



The geolocation dataset will be retained without deduplication. A generated surrogate identifier will be used as its primary key in relational implementations. Customer and seller ZIP prefixes will not have enforced foreign key constraints against the raw geolocation table.



\### Final Referential Integrity Policy



All validated primary and foreign key relationships will be implemented consistently across the relational databases.



Optional or incomplete reference relationships will not be enforced as mandatory foreign keys. Original CSV records and source values will be preserved without arbitrary deletion or imputation.


# Database Schema: Primary Keys and Foreign Keys

This section documents the primary keys (PK), composite primary keys, and foreign keys (FK) identified through structural inspection and data validation of the nine Olist CSV files.

## 1. Customers

**Source:** `olist_customers_dataset.csv`

| Column | Key Type | References |
|---|---|---|
| customer_id | PRIMARY KEY |   |
| customer_unique_id |   |   |
| customer_zip_code_prefix |   |   |
| customer_city |   |   |
| customer_state |   |   |

## 2. Orders

**Source:** `olist_orders_dataset.csv`

| Column | Key Type | References |
|---|---|---|
| order_id | PRIMARY KEY |   |
| customer_id | FOREIGN KEY | customers.customer_id |
| order_status |   |   |
| order_purchase_timestamp |   |   |
| order_approved_at |   |   |
| order_delivered_carrier_date |   |   |
| order_delivered_customer_date |   |   |
| order_estimated_delivery_date |   |   |

## 3. Order Items

**Source:** `olist_order_items_dataset.csv`

| Column | Key Type | References |
|---|---|---|
| order_id | COMPOSITE PK; FOREIGN KEY | orders.order_id |
| order_item_id | COMPOSITE PK |   |
| product_id | FOREIGN KEY | products.product_id |
| seller_id | FOREIGN KEY | sellers.seller_id |
| shipping_limit_date |   |   |
| price |   |   |
| freight_value |   |   |

**Composite Primary Key:** `(order_id, order_item_id)`

## 4. Order Payments

**Source:** `olist_order_payments_dataset.csv`

| Column | Key Type | References |
|---|---|---|
| order_id | COMPOSITE PK; FOREIGN KEY | orders.order_id |
| payment_sequential | COMPOSITE PK |   |
| payment_type |   |   |
| payment_installments |   |   |
| payment_value |   |   |

**Composite Primary Key:** `(order_id, payment_sequential)`

## 5. Order Reviews

**Source:** `olist_order_reviews_dataset.csv`

| Column | Key Type | References |
|---|---|---|
| review_id | COMPOSITE PK |   |
| order_id | COMPOSITE PK; FOREIGN KEY | orders.order_id |
| review_score |   |   |
| review_comment_title |   |   |
| review_comment_message |   |   |
| review_creation_date |   |   |
| review_answer_timestamp |   |   |

**Composite Primary Key:** `(review_id, order_id)`

**Validation:** All 99,224 combinations are unique. The original review_id is not unique by itself.

## 6. Products

**Source:** `olist_products_dataset.csv`

| Column | Key Type | References |
|---|---|---|
| product_id | PRIMARY KEY |   |
| product_category_name | OPTIONAL LOGICAL REFERENCE | product_category_name_translation.product_category_name |
| product_name_lenght |   |   |
| product_description_lenght |   |   |
| product_photos_qty |   |   |
| product_weight_g |   |   |
| product_length_cm |   |   |
| product_height_cm |   |   |
| product_width_cm |   |   |

**Note:** The category relationship is not enforced as a foreign key because two product categories have no corresponding translation records.

## 7. Sellers

**Source:** `olist_sellers_dataset.csv`

| Column | Key Type | References |
|---|---|---|
| seller_id | PRIMARY KEY |   |
| seller_zip_code_prefix |   |   |
| seller_city |   |   |
| seller_state |   |   |

## 8. Geolocation

**Source:** `olist_geolocation_dataset.csv`

| Column | Key Type | References |
|---|---|---|
| geolocation_record_id | GENERATED PRIMARY KEY |   |
| geolocation_zip_code_prefix |   |   |
| geolocation_lat |   |   |
| geolocation_lng |   |   |
| geolocation_city |   |   |
| geolocation_state |   |   |

**Note:** `geolocation_record_id` is a generated surrogate key for the relational implementation. The original CSV does not contain this column. ZIP prefixes are not unique and are not enforced as foreign keys.

**Validation results:**
- Total records: 1,000,163
- Distinct ZIP prefixes: 19,015
- Duplicate ZIP-prefix rows: 981,148
- Customer ZIP prefixes without a match: 157
- Seller ZIP prefixes without a match: 7

## 9. Product Category Translation

**Source:** `product_category_name_translation.csv`

| Column | Key Type | References |
|---|---|---|
| product_category_name | PRIMARY KEY |   |
| product_category_name_english |   |   |

**Note:** The Portuguese category name is unique across all 71 translation records.

---

## 10. Consolidated Primary Key and Foreign Key Summary

| Table | Primary Key | Foreign Keys |
|---|---|---|
| Customers | customer_id | None |
| Orders | order_id | customer_id |
| Order Items | order_id + order_item_id | order_id, product_id, seller_id |
| Order Payments | order_id + payment_sequential | order_id |
| Order Reviews | review_id + order_id | order_id |
| Products | product_id | None enforced |
| Sellers | seller_id | None |
| Geolocation | geolocation_record_id (generated) | None |
| Category Translation | product_category_name | None |

## 11. Referential Integrity Validation Results

The following foreign key relationships were validated against the original CSV files:

| Relationship | Validation Result |
|---|---|
| Orders.customer_id -> Customers.customer_id | PASS |
| Order_Items.order_id -> Orders.order_id | PASS |
| Order_Items.product_id -> Products.product_id | PASS |
| Order_Items.seller_id -> Sellers.seller_id | PASS |
| Order_Payments.order_id -> Orders.order_id | PASS |
| Order_Reviews.order_id -> Orders.order_id | PASS |

All six validated relationships have zero unmatched references.

Additional findings:

- All six natural or composite primary keys listed above passed uniqueness validation.
- The Reviews composite primary key passed validation.
- The Category Translation primary key passed uniqueness validation.
- Geolocation requires a generated surrogate primary key.
- The product-category relationship remains optional due to two unmatched category names.
- All original records will be preserved without deduplication.

## 12. Cross-Database Implementation Policy

The logical data model and source records will remain consistent across PostgreSQL, MongoDB, and CockroachDB.

- PostgreSQL and CockroachDB will implement the validated primary keys and applicable foreign key constraints.
- MongoDB will use document identifiers and unique indexes to represent the same logical record identities. Referential relationships will be maintained and validated by the application or ingestion process where native foreign key constraints are unavailable.
- Composite keys will be represented consistently across all three systems.
- Generated geolocation identifiers will be deterministic across database imports.
- Original source identifiers and records will be preserved.

