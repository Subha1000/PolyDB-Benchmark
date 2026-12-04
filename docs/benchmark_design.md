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

