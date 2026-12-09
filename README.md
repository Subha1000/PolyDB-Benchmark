# PolyDB-Benchmark

A comparative performance evaluation of relational, NoSQL, and NewSQL database systems using real-world e-commerce data and representative database workloads.

## Overview

**PolyDB-Benchmark** is a Python-based benchmarking project that evaluates the query execution performance of three database systems: PostgreSQL, MongoDB, and CockroachDB.

The project investigates how different database architectures and data representations influence execution latency when processing common e-commerce operations. Using the same underlying dataset, each database system is evaluated against seven workloads covering record retrieval, relational data access, filtering, aggregation, and updates.

The benchmark uses the [Olist Brazilian E-Commerce Public Dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) to provide a realistic and reproducible basis for comparison.

## Research Objective

The primary research question is:

> How does the query performance of traditional relational, NoSQL, and NewSQL database systems compare across representative e-commerce data-management workloads?

The project compares:

- **PostgreSQL:** A traditional relational database management system.
- **MongoDB:** A NoSQL document-oriented database.
- **CockroachDB:** A NewSQL distributed SQL database.

The objective is to examine workload-specific performance differences rather than assume that one database architecture is universally faster than another.

## Database Systems

| Database | Version | Database Model | Configuration |
|---|---|---|---|
| PostgreSQL | 16 | Relational | Local Docker deployment |
| MongoDB | 7 | NoSQL document | Local Docker deployment |
| CockroachDB | 24.3.0 | NewSQL / Distributed SQL | Single-node local development configuration |

### Database Implementations

Each database uses a physical data representation appropriate to its architecture.

**PostgreSQL**

The dataset is organized into nine relational tables using primary keys, foreign keys, and secondary indexes. Data loading uses pandas with a chunk size of 10,000 records and PostgreSQL COPY operations.

**MongoDB**

The dataset is represented using seven collections. Order items and payment records are embedded within order documents to support retrieval of an order and its associated information through a document-oriented structure.

**CockroachDB**

The dataset is organized into nine relational tables with primary keys, foreign keys, and secondary indexes. CockroachDB is deployed using its single-node insecure development configuration. This allows evaluation of its SQL-based query performance without introducing multi-node deployment variables.

Although the physical data representations differ, the benchmark workloads are designed to perform equivalent logical operations and return equivalent expected results.

## Dataset

The benchmark uses the **Olist Brazilian E-Commerce Public Dataset**, a publicly available dataset representing an e-commerce marketplace in Brazil.

The dataset contains nine CSV files with a total of **1,550,922 source records**.

| Dataset Component | Source Records |
|---|---:|
| Customers | 99,441 |
| Geolocation | 1,000,163 |
| Order Items | 112,650 |
| Order Payments | 103,886 |
| Order Reviews | 99,224 |
| Orders | 99,441 |
| Products | 32,951 |
| Sellers | 3,095 |
| Product Category Translations | 71 |
| **Total** | **1,550,922** |

The dataset supports a variety of database operations involving customers, orders, products, payments, sellers, and other related entities.

The same source dataset is loaded into all three database systems, with differences in physical schema and document structure reflecting the respective database models.

**Dataset source:** [Olist Brazilian E-Commerce Public Dataset – Kaggle](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)

Refer to the dataset provider's licensing terms before redistributing the original data. The dataset is distributed under a CC BY-NC-SA 4.0 license.

## Benchmark Workloads

Seven workloads were implemented to evaluate different types of database operations.

| ID | Workload | Description |
|---|---|---|
| W1 | Point Lookup | Retrieve a customer using a specific customer identifier. |
| W2 | Order Details | Retrieve an order together with its associated order items and payment records. |
| W3 | Customer History | Retrieve orders associated with a customer using the customer unique identifier. |
| W4 | Date-Range Search | Retrieve delivered orders within a specified date range. |
| W5 | Payment Aggregation | Aggregate payment records by payment type. |
| W6 | Product Aggregation | Aggregate product sales and freight values by product category. |
| W7 | Update and Restore | Update a single order record and restore its original status. |

All workloads use predetermined inputs and expected results to support repeatable execution and result validation.

Additional workload details and selected benchmark inputs are documented in:

`docs/benchmark_workloads.md`

## Technology Stack

### Database and Runtime

- PostgreSQL 16
- MongoDB 7
- CockroachDB 24.3.0
- Python 3.11.18

### Containerization and Environment

- Docker Desktop 4.101.0
- Docker Engine 29.10.1
- Docker Compose 5.8.1
- Windows with WSL2

### Benchmarking

- Python high-resolution performance counter (`time.perf_counter_ns`)
- Database-specific Python drivers
- CSV-based raw measurement and summary output

## Benchmark Methodology

The formal benchmark was conducted using three independent measurement rounds.

| Parameter | Configuration |
|---|---:|
| Database systems | 3 |
| Workloads | 7 |
| Warm-up iterations per workload per round | 3 |
| Measured iterations per workload per round | 30 |
| Independent measurement rounds | 3 |
| Samples per database-workload combination | 90 |
| Total measured executions | 1,890 |

### Database Execution Order

To reduce systematic ordering effects, database execution order was rotated across the three rounds.

| Round | Execution Order |
|---|---|
| Round 1 | PostgreSQL → CockroachDB → MongoDB |
| Round 2 | CockroachDB → MongoDB → PostgreSQL |
| Round 3 | MongoDB → PostgreSQL → CockroachDB |

Each database connection was established once per round and reused across the workloads. Warm-up executions were excluded from measured samples, and workload outputs were validated against expected results.

### Performance Metrics

The benchmark collected the following performance metrics:

- **Average latency:** Arithmetic mean of measured execution times.
- **Median latency (P50):** Middle execution time.
- **P95 latency:** 95th-percentile execution time.
- **P99 latency:** 99th-percentile execution time.
- **Coefficient of variation (CV):** Calculated across the three independent round averages to describe variation between rounds.
- **Latency-equivalent operations per second:** Derived as the reciprocal of mean latency expressed in seconds.

Latency was measured at the Python application level and includes database driver and communication overhead. It represents the elapsed time experienced by the benchmarking application, not isolated database-engine processing time.

The latency-equivalent operations-per-second metric is a derived indicator and must not be interpreted as actual concurrent throughput.

## Benchmark Results

The formal benchmark completed on **December 7, 2026**, producing 1,890 measured executions across 21 database-workload combinations.

### Average Execution Latency

All values are in milliseconds. Lower values indicate faster execution.

| Workload | PostgreSQL | MongoDB | CockroachDB |
|---|---:|---:|---:|
| W1: Point Lookup | **1.167** | 2.871 | 2.039 |
| W2: Order Details | **1.995** | 2.113 | 4.798 |
| W3: Customer History | **6.887** | 29.079 | 43.676 |
| W4: Date-Range Search | **52.906** | 204.935 | 383.594 |
| W5: Payment Aggregation | **15.071** | 111.604 | 45.585 |
| W6: Product Aggregation | **55.075** | 2,842.452 | 141.982 |
| W7: Update and Restore | 3.298 | **1.413** | 8.016 |

Bold values identify the lowest average latency for each workload.

### Key Findings

1. **PostgreSQL achieved the lowest average latency in six of seven workloads.** It performed particularly well in customer history retrieval, date-range searches, and aggregation operations.

2. **MongoDB achieved the lowest average latency in W7.** Its document-oriented implementation performed well for the specific single-record update operation evaluated.

3. **MongoDB exhibited substantially higher latency in W6.** The product aggregation workload required processing order items, retrieving product information, and resolving product category translations. The aggregation pipeline was optimized to perform category-translation lookups after grouping by category, reducing repeated lookup operations.

4. **CockroachDB did not achieve the lowest average latency in any workload.** However, it was evaluated in a single-node configuration, so its distributed execution and horizontal scalability capabilities were not tested.

5. **Database performance varied by workload.** The results demonstrate that data representation, indexing, query implementation, and deployment configuration influence execution latency.

These findings apply to the specific dataset, workloads, software versions, and deployment configurations used in this experiment.

## Project Structure

The primary project components are organized as follows:

```text
PolyDB-Benchmark/
│
├── benchmarking/
│   ├── workloads/
│   │   ├── w1_point_lookup.py
│   │   ├── w2_order_details.py
│   │   ├── w3_customer_history.py
│   │   ├── w4_date_range_search.py
│   │   ├── w5_payment_aggregation.py
│   │   └── w6_product_aggregation.py
│   │
│   └── run_benchmarks.py
│
├── docs/
│   └── benchmark_workloads.md
│
├── results/
│   ├── benchmark_raw_20261207_131700_185539.csv
│   └── benchmark_summary_20261207_131700_185539.csv
│
└── README.md
```

*Note: This is an overview of the primary benchmark components, not an exhaustive listing of every project file.*

## Running the Benchmark

### Prerequisites

Before running the benchmark, ensure that:

- Python 3.11.18 is installed.
- PostgreSQL 16, MongoDB 7, and CockroachDB 24.3.0 are available.
- Docker Desktop and Docker Compose are installed.
- All three databases are configured and running.
- The Olist dataset has been loaded into all three databases.
- Database connection settings and required Python dependencies are configured.

**Important:** The benchmark runner assumes that the databases have already been populated and configured. Running the benchmark does not require reloading the dataset.

### Execute the Benchmark

From the project root directory, activate the project's Python environment and execute:

```powershell
python benchmarking\run_benchmarks.py
```

The default formal benchmark configuration uses three warm-up iterations, 30 measured iterations, and three independent rounds.

### Benchmark Output

The benchmark generates two timestamped CSV files in the `results/` directory.

**Raw results**

The raw results file contains individual execution measurements with the following fields:

- `database`
- `workload`
- `round`
- `iteration`
- `database_order`
- `latency_ns`
- `latency_ms`

**Summary results**

The summary results file contains aggregated measurements for each database-workload combination, including:

- `sample_count`
- `average_ms`
- `median_ms`
- `p95_ms`
- `p99_ms`
- `latency_equivalent_ops_sec`
- `run_status`

The raw CSV file supports further analysis, while the summary CSV provides the aggregated statistics used to prepare the benchmark results.

## Experimental Limitations

The experiment has several limitations that should be considered when interpreting the results.

- **Single-node CockroachDB deployment:** The benchmark did not evaluate multi-node distributed execution, replication, or horizontal scaling.
- **Local environment:** All database systems were evaluated in a local Docker-based environment rather than across distributed cloud infrastructure.
- **No concurrent workload testing:** The benchmark measured sequential workload execution and did not evaluate concurrent users, sustained throughput, or performance under controlled load.
- **No resource utilization analysis:** CPU utilization, memory consumption, disk I/O, and storage efficiency were not evaluated as performance metrics.
- **No cloud-native database evaluation:** The experiment did not benchmark serverless or cloud-native database deployments.
- **Workload-specific results:** The seven workloads represent selected e-commerce operations and do not cover every database access pattern.
- **Update timing differences:** W7 used implementation-specific update mechanisms and timing boundaries, so its results should be interpreted as a comparison of the implemented update operations rather than a universal write-performance measurement.
- **Dataset scale:** Although the dataset contains more than 1.5 million source records, it represents a practical medium-sized dataset rather than a massive distributed big data environment.

Future work could extend the experiment by evaluating multi-node CockroachDB clusters, cloud-native databases, larger datasets, concurrent workloads, and resource utilization.

## Reproducibility

The benchmark is designed to support reproducible database performance comparisons through:

- A common source dataset across all database systems.
- Predetermined workload inputs.
- Expected-result validation.
- Consistent warm-up and measurement settings.
- Three independent measurement rounds.
- Rotated database execution order.
- Raw execution records and aggregated CSV summaries.

The formal benchmark results are retained in the `results/` directory for further analysis.

## References and Data Attribution

Olist Brazilian E-Commerce Public Dataset:

https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce

The dataset is attributed to Olist and its dataset contributors. Consult the Kaggle dataset page for the applicable licensing terms and attribution requirements before redistribution.

## Author

**Subhashree Susindran**

Developed as an academic database performance evaluation project for CSIT 565 – Big Data and Database Systems.

**Research Topic:** The Evolution from Traditional Relational Databases to Newer Database Models in the Big Data Era.
