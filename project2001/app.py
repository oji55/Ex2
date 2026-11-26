"""Flask frontend for the merged order/customer SQLite database.

The page polls /api/data, which returns the current table contents together
with a version hash of that data, so the browser re-renders only when the
database actually changes.
"""

import hashlib
import json
import os
import sqlite3

from flask import Flask, g, jsonify, render_template

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "merged_data.db")

app = Flask(__name__)


def get_db():
    """Open one SQLite connection per request."""
    if "db" not in g:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        g.db = conn
    return g.db


@app.teardown_appcontext
def close_db(_exc):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def read_tables():
    db = get_db()
    try:
        merged = [
            dict(row)
            for row in db.execute(
                """SELECT order_id, customer_id, amount, currency, amount_cny,
                          customer_name, region
                   FROM merged_data ORDER BY order_id"""
            )
        ]
        summary = [
            dict(row)
            for row in db.execute(
                "SELECT region, avg_amount_cny FROM region_summary ORDER BY region"
            )
        ]
    except sqlite3.OperationalError as exc:
        # Surface a helpful message instead of a 500 if the DB has not been built yet.
        raise RuntimeError(
            f"Database at {DB_PATH} is missing expected tables. "
            "Run clean_and_merge.py first."
        ) from exc
    return merged, summary


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/data")
def api_data():
    merged, summary = read_tables()
    fingerprint = json.dumps(
        {"merged": merged, "summary": summary}, sort_keys=True, default=str
    )
    version = hashlib.sha256(fingerprint.encode("utf-8")).hexdigest()[:12]
    return jsonify({"version": version, "merged": merged, "summary": summary})


if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
