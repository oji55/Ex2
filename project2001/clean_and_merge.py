"""Clean, convert and merge order/customer data into an SQLite database.

Uses only the Python standard library (csv and sqlite3) so no third-party
packages such as pandas are required.
"""

import csv
import os
import sqlite3
from collections import defaultdict

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
DB_PATH = os.path.join(BASE_DIR, "merged_data.db")

CURRENCY_TO_CNY = {
    "USD": 6.9,
    "EUR": 7.5,
    "CNY": 1.0,
    "JPY": 0.05,
}


def read_csv(path):
    """Read a CSV-style text file and return a list of dict rows."""
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def deduplicate(rows):
    """Remove duplicate rows while preserving the original order."""
    seen = set()
    unique = []
    for row in rows:
        key = tuple(row.items())
        if key not in seen:
            seen.add(key)
            unique.append(row)
    return unique


def clean_and_merge():
    # 1. Read the two data files
    customers = read_csv(os.path.join(DATA_DIR, "customer.txt"))
    orders = read_csv(os.path.join(DATA_DIR, "order.txt"))

    # 2. Remove duplicate records from both datasets
    customers = deduplicate(customers)
    orders = deduplicate(orders)

    # 3. Convert all amounts to CNY into a new column
    for order in orders:
        rate = CURRENCY_TO_CNY[order["currency"].strip().upper()]
        order["amount_cny"] = float(order["amount"]) * rate

    # 4. Join orders with customers on customer_id (inner join)
    customer_by_id = {c["customer_id"]: c for c in customers}
    merged = []
    for order in orders:
        customer = customer_by_id.get(order["customer_id"])
        if customer is None:
            continue
        merged.append({
            "order_id": order["order_id"],
            "customer_id": order["customer_id"],
            "amount": float(order["amount"]),
            "currency": order["currency"],
            "amount_cny": order["amount_cny"],
            "customer_name": customer["customer_name"],
            "region": customer["region"],
        })

    # 5. Write the merged data and 6. the region summary into SQLite
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("DROP TABLE IF EXISTS merged_data")
        conn.execute(
            """CREATE TABLE merged_data (
                   order_id      TEXT,
                   customer_id   TEXT,
                   amount        REAL,
                   currency      TEXT,
                   amount_cny    REAL,
                   customer_name TEXT,
                   region        TEXT
               )"""
        )
        conn.executemany(
            """INSERT INTO merged_data
               (order_id, customer_id, amount, currency, amount_cny, customer_name, region)
               VALUES (:order_id, :customer_id, :amount, :currency,
                       :amount_cny, :customer_name, :region)""",
            merged,
        )

        # Summary table: average amount_cny by region
        totals = defaultdict(lambda: [0.0, 0])
        for row in merged:
            totals[row["region"]][0] += row["amount_cny"]
            totals[row["region"]][1] += 1

        conn.execute("DROP TABLE IF EXISTS region_summary")
        conn.execute(
            """CREATE TABLE region_summary (
                   region         TEXT,
                   avg_amount_cny REAL
               )"""
        )
        conn.executemany(
            "INSERT INTO region_summary (region, avg_amount_cny) VALUES (?, ?)",
            [
                (region, total / count)
                for region, (total, count) in sorted(totals.items())
            ],
        )

    print(f"Database written to: {DB_PATH}")
    print(f"Merged rows: {len(merged)}")
    print("\nRegion summary (avg amount_cny):")
    for region, (total, count) in sorted(totals.items()):
        print(f"  {region}: {total / count:.2f}  (from {count} order(s))")


if __name__ == "__main__":
    clean_and_merge()
