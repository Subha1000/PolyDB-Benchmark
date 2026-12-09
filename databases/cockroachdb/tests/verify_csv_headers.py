from pathlib import Path
import sys

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(PROJECT_ROOT))

from databases.cockroachdb.load_olist import (
    CSV_FILES,
    TABLES,
    RAW_DATA_DIR,
)


def main():
    failed = False

    print("=" * 60)
    print("COCKROACHDB CSV HEADER VERIFICATION")
    print("=" * 60)

    for table_name, filename in CSV_FILES.items():
        csv_path = RAW_DATA_DIR / filename

        if not csv_path.exists():
            print(f"MISSING: {filename}")
            failed = True
            continue

        actual_columns = list(
            pd.read_csv(csv_path, nrows=0).columns
        )

        expected_columns = [
            column
            for column in TABLES[table_name]
            if column != "geolocation_record_id"
        ]

        if actual_columns == expected_columns:
            print(
                f"{table_name}: PASS | "
                f"{len(actual_columns)} columns"
            )
        else:
            print(f"{table_name}: FAIL")
            print("Expected:", expected_columns)
            print("Actual:  ", actual_columns)
            failed = True

    print("=" * 60)

    if failed:
        print("CSV VERIFICATION FAILED")
        sys.exit(1)

    print("ALL NINE CSV FILES PASSED")


if __name__ == "__main__":
    main()