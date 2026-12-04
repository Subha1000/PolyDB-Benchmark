import psycopg2
from psycopg2.extras import execute_values
from config import COCKROACH_CONFIG

conn = psycopg2.connect(**COCKROACH_CONFIG)

try:
    cur = conn.cursor()

    cur.execute("SET experimental_enable_temp_tables = 'on'")
    cur.execute("""
        CREATE TEMP TABLE loader_test (
            id INT PRIMARY KEY,
            value STRING
        )
    """)

    execute_values(
        cur,
        "INSERT INTO loader_test (id, value) VALUES %s",
        [(1, "test"), (2, None)]
    )

    cur.execute("SELECT COUNT(*), COUNT(value) FROM loader_test")
    total, non_null = cur.fetchone()

    print("Total rows:", total)
    print("Non-NULL values:", non_null)
    print("NULL preserved:", non_null == 1)

finally:
    conn.rollback()
    conn.close()