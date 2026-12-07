# PolyDB-Benchmark: Workload Specification

## 1. Objective

This document defines the standardized workloads used to compare PostgreSQL 16, MongoDB 7, and CockroachDB 24.3 using the Brazilian E-Commerce Public Dataset by Olist.

The benchmark evaluates point reads, related-record retrieval, filtered queries, aggregation, and updates across relational, document-oriented, and distributed-SQL database models.

CockroachDB is evaluated as a single-node deployment in this experiment.

## 2. Benchmark Protocol

- Execute one database at a time.
- Use identical logical input parameters across databases.
- Perform 10 warm-up executions per workload.
- Perform 100 measured executions per workload.
- Conduct 5 independent measurement rounds.
- Begin with a single client and sequential workload execution.
- Validate query results before accepting timing measurements.
- Record client-observed operation latency.
- Collect CPU and memory utilization.
- Record database storage size.
- Do not modify existing database data during read-only workloads.

These are planned settings. They must be confirmed in the implementation before being reported as completed experimental procedures.

## 3. Workload Definitions

### W1 - Point Lookup

Retrieve one customer using the customer primary key.

- PostgreSQL: customers table lookup by customer_id.
- MongoDB: customers collection lookup by _id.
- CockroachDB: customers table lookup by customer_id.

Expected result: exactly one customer record.

### W2 - Order with Related Data

Retrieve one order together with its associated order items and payment records.

- PostgreSQL: retrieve the order and its order_items and order_payments using separate queries or appropriately aggregated subqueries.
- MongoDB: retrieve an order document containing embedded order_items and payments.
- CockroachDB: use the equivalent relational retrieval strategy as PostgreSQL.

Expected result: identical order information, item records, and payment records. Avoid join multiplication when an order has multiple items and payments.

### W3 - Customer Order History

Retrieve all orders associated with a specified customer.

- PostgreSQL: filter orders by customer_id.
- MongoDB: filter orders by customer_id.
- CockroachDB: filter orders by customer_id.

Expected result: equivalent order records and matching result counts.

### W4 - Filtered Order Search

Retrieve orders matching a specified order status and purchase timestamp range.

- PostgreSQL: filter orders by order_status and order_purchase_timestamp.
- MongoDB: apply equivalent document filters.
- CockroachDB: apply equivalent SQL filters.

Expected result: identical matching order identifiers and counts.

### W5 - Payment Aggregation

Calculate payment totals grouped by payment type.

- PostgreSQL: aggregate order_payments by payment_type.
- MongoDB: unwind and aggregate embedded payments from order documents.
- CockroachDB: aggregate order_payments by payment_type.

Expected result: matching payment counts and monetary totals for each payment type.

### W6 - Product Sales Analysis

Calculate sales metrics grouped by product category.

- PostgreSQL: join order_items, products, and category translations.
- MongoDB: unwind embedded order items and use product references to retrieve corresponding product and category information.
- CockroachDB: join order_items, products, and category translations.

Expected result: matching category-level sales metrics.

### W7 - Single-Record Update

Update the status of a selected order and restore its original value.

- PostgreSQL: update one orders row.
- MongoDB: update one order document.
- CockroachDB: update one orders row.

Measure the update operation separately from the restoration operation.

Expected result: the selected record is updated successfully and restored to its original state.

## 4. Performance Metrics

For each workload, collect:

- Average latency (milliseconds)
- Median latency (milliseconds)
- P95 latency (milliseconds)
- P99 latency (milliseconds)
- Throughput (operations per second)
- CPU utilization
- Memory utilization

Record database storage separately.

## 5. Experimental Limitations

- Client-observed latency includes database-driver and communication overhead.
- Database-specific ingestion methods differ and must be documented.
- CockroachDB is running in single-node mode; distributed scaling and fault tolerance are not evaluated.
- Warm-up measurements do not represent cold-start performance.
- Results must be interpreted in the context of database schemas, indexes, drivers, and the execution environment.
