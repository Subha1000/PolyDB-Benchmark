
"""Sequential benchmark runner for PolyDB-Benchmark.

Runs PostgreSQL, CockroachDB, and MongoDB sequentially.
Rotates database execution order between measurement rounds.
Records client-observed latency and preserves partial results.
"""

import argparse
import csv
import statistics
import sys
from datetime import datetime
from pathlib import Path
from time import perf_counter_ns

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from benchmarking.connections import (
    connect_postgres,
    connect_cockroach,
    connect_mongodb,
)

from benchmarking.benchmark_inputs import (
    WARMUP_ITERATIONS,
    MEASURED_ITERATIONS,
    INDEPENDENT_ROUNDS,
)

from benchmarking.workloads.w1_point_lookup import (
    postgres_w1, cockroach_w1, mongodb_w1,
)
from benchmarking.workloads.w2_order_details import (
    postgres_w2, cockroach_w2, mongodb_w2, validate_w2_result,
)
from benchmarking.workloads.w3_customer_history import (
    postgres_w3, cockroach_w3, mongodb_w3, validate_w3_result,
)
from benchmarking.workloads.w4_filtered_orders import (
    postgres_w4, cockroach_w4, mongodb_w4, validate_w4_result,
)
from benchmarking.workloads.w5_payment_aggregation import (
    postgres_w5, cockroach_w5, mongodb_w5, validate_w5_result,
)
from benchmarking.workloads.w6_product_sales import (
    postgres_w6, cockroach_w6, mongodb_w6, validate_w6_result,
)
from benchmarking.workloads.w7_single_update import (
    postgres_w7, cockroach_w7, mongodb_w7,
)

RESULTS_DIR = PROJECT_ROOT / "results"

DATABASES = (
    "PostgreSQL",
    "CockroachDB",
    "MongoDB",
)


def validate_w1(result, database_name):
    """Ensure the selected customer was found."""
    if result is None:
        raise AssertionError(
            f"{database_name}: W1 customer was not found."
        )


def validate_w7(result, database_name):
    """Ensure W7 returned a positive elapsed time."""
    if not isinstance(result, int) or result <= 0:
        raise AssertionError(
            f"{database_name}: W7 returned an invalid timing."
        )


def build_workloads(database_name, connection=None, db=None):
    """Build workload definitions for the selected database."""

    if database_name == "PostgreSQL":
        functions = [
            postgres_w1, postgres_w2, postgres_w3, postgres_w4,
            postgres_w5, postgres_w6, postgres_w7,
        ]
        argument = connection

    elif database_name == "CockroachDB":
        functions = [
            cockroach_w1, cockroach_w2, cockroach_w3, cockroach_w4,
            cockroach_w5, cockroach_w6, cockroach_w7,
        ]
        argument = connection

    else:
        functions = [
            mongodb_w1, mongodb_w2, mongodb_w3, mongodb_w4,
            mongodb_w5, mongodb_w6, mongodb_w7,
        ]
        argument = db

    validators = [
        validate_w1,
        validate_w2_result,
        validate_w3_result,
        validate_w4_result,
        validate_w5_result,
        validate_w6_result,
        validate_w7,
    ]

    return [
        {
            "name": f"W{index}",
            "function": function,
            "argument": argument,
            "validator": validator,
        }
        for index, (function, validator) in enumerate(
            zip(functions, validators),
            start=1,
        )
    ]


def execute_workload(
    workload,
    database_name,
    is_mongodb,
    validate=False,
):
    """Execute a workload and return client-observed latency in ns."""

    function = workload["function"]
    argument = workload["argument"]

    try:
        if workload["name"] == "W7":
            # W7 measures its own update and commit operation.
            # Restoration is deliberately outside its timer.
            latency_ns = function(argument)
            result = latency_ns

        else:
            start = perf_counter_ns()
            result = function(argument)
            latency_ns = perf_counter_ns() - start

    finally:
        # End SQL read transactions outside the measured interval.
        # W7 commits its update and restoration internally.
        if not is_mongodb:
            argument.rollback()

    if validate:
        workload["validator"](result, database_name)

    return latency_ns


def calculate_percentile(values, percentile):
    """Calculate a percentile using linear interpolation."""
    ordered = sorted(values)

    if len(ordered) == 1:
        return ordered[0]

    position = (len(ordered) - 1) * percentile / 100
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    fraction = position - lower

    return (
        ordered[lower] * (1 - fraction)
        + ordered[upper] * fraction
    )


def summarize_workload(database_name, workload_name, measurements):
    """Calculate latency statistics for one database workload."""

    average_ns = statistics.fmean(measurements)

    return {
        "database": database_name,
        "workload": workload_name,
        "sample_count": len(measurements),
        "average_ms": average_ns / 1_000_000,
        "median_ms": statistics.median(measurements) / 1_000_000,
        "p95_ms": calculate_percentile(measurements, 95) / 1_000_000,
        "p99_ms": calculate_percentile(measurements, 99) / 1_000_000,
        # Reciprocal of average latency, not independently measured
        # concurrent system throughput.
        "latency_equivalent_ops_sec": 1_000_000_000 / average_ns,
    }


def get_database_order(round_number):
    """Rotate database order to reduce systematic order effects."""

    rotation = (round_number - 1) % len(DATABASES)
    return DATABASES[rotation:] + DATABASES[:rotation]


def run_database_round(
    database_name,
    round_number,
    warmups,
    iterations,
    raw_records,
    measurement_store,
    validated_workloads,
    database_order,
):
    """Run all seven workloads for one database in one round."""

    print(f"\n{'=' * 65}")
    print(f"Starting benchmark: {database_name} | Round {round_number}")
    print(f"{'=' * 65}")

    client = None
    connection = None
    db = None
    is_mongodb = database_name == "MongoDB"

    try:
        if database_name == "PostgreSQL":
            connection = connect_postgres()

        elif database_name == "CockroachDB":
            connection = connect_cockroach()

        else:
            client, db = connect_mongodb()

        workloads = build_workloads(
            database_name,
            connection=connection,
            db=db,
        )

        for workload in workloads:
            workload_name = workload["name"]
            key = (database_name, workload_name)

            print(f"\n{database_name} | {workload_name}")

            # Validate the first warm-up result for each
            # database/workload combination.
            for warmup_number in range(warmups):
                should_validate = key not in validated_workloads

                execute_workload(
                    workload,
                    database_name,
                    is_mongodb,
                    validate=should_validate,
                )

                if should_validate:
                    validated_workloads.add(key)

            # When warmups are disabled, perform one untimed
            # validation execution before collecting measurements.
            if key not in validated_workloads:
                execute_workload(
                    workload,
                    database_name,
                    is_mongodb,
                    validate=True,
                )
                validated_workloads.add(key)

            measured_values = measurement_store.setdefault(key, [])

            for iteration in range(1, iterations + 1):
                latency_ns = execute_workload(
                    workload,
                    database_name,
                    is_mongodb,
                    validate=False,
                )

                measured_values.append(latency_ns)

                raw_records.append({
                    "database": database_name,
                    "workload": workload_name,
                    "round": round_number,
                    "iteration": iteration,
                    "database_order": " -> ".join(database_order),
                    "latency_ns": latency_ns,
                    "latency_ms": latency_ns / 1_000_000,
                })

            summary = summarize_workload(
                database_name,
                workload_name,
                measured_values,
            )

            print(
                f"  Average: {summary['average_ms']:.4f} ms | "
                f"Median: {summary['median_ms']:.4f} ms | "
                f"P95: {summary['p95_ms']:.4f} ms | "
                f"Samples: {summary['sample_count']}"
            )

    finally:
        if connection is not None:
            connection.close()

        if client is not None:
            client.close()

    print(f"\nCompleted: {database_name} | Round {round_number}")


def build_summary_records(measurement_store):
    """Build summary rows from all available measurements."""

    summaries = []

    for (database_name, workload_name), measurements in sorted(
        measurement_store.items()
    ):
        if measurements:
            summaries.append(
                summarize_workload(
                    database_name,
                    workload_name,
                    measurements,
                )
            )

    return summaries


def save_results(raw_records, summaries, run_status):
    """Save raw measurements and summary statistics to CSV files."""

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

    raw_path = RESULTS_DIR / f"benchmark_raw_{timestamp}.csv"
    summary_path = RESULTS_DIR / f"benchmark_summary_{timestamp}.csv"

    with raw_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "database",
                "workload",
                "round",
                "iteration",
                "database_order",
                "latency_ns",
                "latency_ms",
            ],
        )
        writer.writeheader()
        writer.writerows(raw_records)

    with summary_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "database",
                "workload",
                "sample_count",
                "average_ms",
                "median_ms",
                "p95_ms",
                "p99_ms",
                "latency_equivalent_ops_sec",
                "run_status",
            ],
        )
        writer.writeheader()

        for summary in summaries:
            row = dict(summary)
            row["run_status"] = run_status
            writer.writerow(row)

    return raw_path, summary_path


def main():
    parser = argparse.ArgumentParser(
        description="Run PolyDB-Benchmark across three database systems."
    )

    parser.add_argument(
        "--warmups",
        type=int,
        default=WARMUP_ITERATIONS,
    )
    parser.add_argument(
        "--iterations",
        type=int,
        default=MEASURED_ITERATIONS,
    )
    parser.add_argument(
        "--rounds",
        type=int,
        default=INDEPENDENT_ROUNDS,
    )

    args = parser.parse_args()

    if args.warmups < 0 or args.iterations < 1 or args.rounds < 1:
        parser.error(
            "Warm-ups must be nonnegative; iterations and rounds must be positive."
        )

    print("PolyDB-Benchmark")
    print("----------------")
    print(f"Warm-ups per workload per round: {args.warmups}")
    print(f"Measured iterations per workload per round: {args.iterations}")
    print(f"Measurement rounds: {args.rounds}")
    print(
        "Measured samples per database/workload: "
        f"{args.iterations * args.rounds}"
    )

    raw_records = []
    measurement_store = {}
    validated_workloads = set()
    run_status = "completed"

    try:
        for round_number in range(1, args.rounds + 1):
            database_order = get_database_order(round_number)

            print(f"\nRound {round_number} database order:")
            print(" -> ".join(database_order))

            for database_name in database_order:
                run_database_round(
                    database_name,
                    round_number,
                    args.warmups,
                    args.iterations,
                    raw_records,
                    measurement_store,
                    validated_workloads,
                    database_order,
                )

    except KeyboardInterrupt:
        run_status = "interrupted"
        print("\nBenchmark interrupted. Saving collected measurements.")

        raise

    except Exception:
        run_status = "failed"
        print("\nBenchmark failed. Saving collected measurements.")

        raise

    finally:
        # Preserve all measurements collected so far, including
        # partial runs that terminate with an exception.
        summaries = build_summary_records(measurement_store)

        raw_path, summary_path = save_results(
            raw_records,
            summaries,
            run_status,
        )

        print("\nResult files:")
        print(f"Raw measurements: {raw_path}")
        print(f"Summary statistics: {summary_path}")
        print(f"Run status: {run_status}")

    print("\n" + "=" * 65)
    print("BENCHMARK COMPLETED")
    print("=" * 65)


if __name__ == "__main__":
    main()
