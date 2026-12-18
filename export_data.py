"""
Export every table in the platform's database to CSV files (one file per table).

Usage (run from anywhere):
    python export_data.py                      # asks where to save the CSV files
    python export_data.py path/to/output       # saves the CSV files in path/to/output
    python export_data.py path/to/output --db path/to/database.db

By default the database is read from backend/database/database.db
next to this script, so it works wherever the project folder is.
"""

import argparse
import csv
import os
import sqlite3

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DB_PATH = os.path.join(BASE_DIR, "backend", "database", "database.db")
DEFAULT_OUTPUT_DIR = os.path.join(BASE_DIR, "exported_data")

TABLES = ["posts", "latest_id", "trial_mode", "questionnaire_responses", "triggered_interventions"]


def main():
    parser = argparse.ArgumentParser(description="Export the platform's database tables to CSV files.")
    parser.add_argument("output_dir", nargs="?",
                        help="Folder to save the CSV files in (created if it does not exist).")
    parser.add_argument("--db", default=DEFAULT_DB_PATH,
                        help="Path to the database file (default: backend/database/database.db).")
    args = parser.parse_args()

    # Ask for the output folder if it was not given on the command line.
    output_dir = args.output_dir
    if not output_dir:
        answer = input(f"Folder to save the CSV files in [{DEFAULT_OUTPUT_DIR}]: ").strip()
        output_dir = answer or DEFAULT_OUTPUT_DIR
    output_dir = os.path.abspath(os.path.expanduser(output_dir))

    db_path = os.path.abspath(os.path.expanduser(args.db))
    if not os.path.exists(db_path):
        print(f"Database not found: {db_path}")
        print("Run `python backend/database/init_db.py` first, or pass the path with --db.")
        return

    os.makedirs(output_dir, exist_ok=True)

    conn = sqlite3.connect(db_path)
    for table in TABLES:
        cursor = conn.execute(f"SELECT * FROM {table}")
        headers = [desc[0] for desc in cursor.description]
        rows = cursor.fetchall()

        csv_path = os.path.join(output_dir, f"{table}.csv")
        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(headers)
            writer.writerows(rows)
        print(f"Exported {len(rows)} rows -> {csv_path}")
    conn.close()


if __name__ == "__main__":
    main()