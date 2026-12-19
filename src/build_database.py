"""Step 1 - build the SQLite database and run all SQL.

raw CSV -> telco_raw (text) -> customers (typed) -> data-quality checks
        -> business analysis tables (CSV) -> customer_features (model-ready)

Run from the project root:  python src/build_database.py
"""
import re
import sqlite3
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW_CSV = ROOT / "data" / "raw" / "telco.csv"
DB_PATH = ROOT / "data" / "churn.db"
SQL_DIR = ROOT / "sql"
TABLES_DIR = ROOT / "outputs" / "tables"
PROCESSED_DIR = ROOT / "data" / "processed"

MARKER = re.compile(r"^-- @query\s+(\S+)(?:\s*\|\s*(\S+))?\s*$", re.M)


def parse_queries(path):
    """Split a .sql file into (name, expected, body) blocks on '-- @query' markers."""
    text = path.read_text()
    marks = list(MARKER.finditer(text))
    blocks = []
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        blocks.append((m.group(1), m.group(2), text[m.end():end].strip()))
    return blocks


def main():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    if DB_PATH.exists():
        DB_PATH.unlink()
    conn = sqlite3.connect(DB_PATH)

    # 1. land the CSV exactly as-is (all text) -------------------------------
    raw = pd.read_csv(RAW_CSV, dtype=str, keep_default_na=False)
    raw.to_sql("telco_raw", conn, index=False)
    print(f"[1/5] loaded telco_raw: {len(raw):,} rows x {raw.shape[1]} columns")

    # 2. schema + cleaning ---------------------------------------------------
    conn.executescript((SQL_DIR / "01_schema.sql").read_text())
    conn.executescript((SQL_DIR / "02_cleaning.sql").read_text())
    n = conn.execute("SELECT COUNT(*) FROM customers").fetchone()[0]
    print(f"[2/5] cleaned into customers: {n:,} rows")

    # 3. data-quality checks -------------------------------------------------
    failures = 0
    print("[3/5] data-quality checks")
    for name, expected, body in parse_queries(SQL_DIR / "03_data_quality_checks.sql"):
        value = int(pd.read_sql_query(body, conn).iloc[0, 0])
        ok = value == int(expected)
        failures += not ok
        print(f"      {'PASS' if ok else 'FAIL'}  {name}  (problem rows = {value}, expected {expected})")
    if failures:
        print(f"{failures} data-quality check(s) failed - stopping.")
        sys.exit(1)

    # 4. business analysis ---------------------------------------------------
    print("[4/5] business questions")
    for name, _, body in parse_queries(SQL_DIR / "04_business_analysis.sql"):
        df = pd.read_sql_query(body, conn)
        df.to_csv(TABLES_DIR / f"{name}.csv", index=False)
        print(f"\n--- {name} ({len(df)} rows)")
        print(df.head(12).to_string(index=False))

    # 5. feature engineering -------------------------------------------------
    conn.executescript((SQL_DIR / "05_feature_engineering.sql").read_text())
    feats = pd.read_sql_query("SELECT * FROM customer_features", conn)
    feats.to_csv(PROCESSED_DIR / "customer_features.csv", index=False)
    print(f"\n[5/5] customer_features: {feats.shape[0]:,} rows x {feats.shape[1]} columns "
          f"(saved to data/processed/customer_features.csv)")
    conn.close()


if __name__ == "__main__":
    main()
