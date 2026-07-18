"""
Part B - Flask Web Application

Connects to the same Supabase table the sensor simulator writes to,
retrieves the stored temperature records, and serves:
  - "/"            an HTML dashboard with a table + live line chart
  - "/api/data"    JSON endpoint used for auto-refresh / filtering
  - "/export/csv"  CSV export of the (optionally filtered) records
"""

import csv
import io
import os
from typing import Optional

from dotenv import load_dotenv
from flask import Flask, Response, jsonify, render_template, request
from supabase import Client, create_client

load_dotenv()

SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY")
TABLE_NAME = "temperature_readings"

app = Flask(__name__)


def get_client() -> Client:
    if not SUPABASE_URL or not SUPABASE_KEY:
        raise RuntimeError(
            "SUPABASE_URL and SUPABASE_KEY must be set. "
            "Copy .env.example to .env and fill in your credentials."
        )
    return create_client(SUPABASE_URL, SUPABASE_KEY)


def fetch_records(start_date: Optional[str] = None, end_date: Optional[str] = None, limit: int = 500):
    """Fetch readings from Supabase, oldest first, optionally filtered by date."""
    client = get_client()
    query = client.table(TABLE_NAME).select("*").order("reading_timestamp", desc=False)
    if start_date:
        query = query.gte("reading_date", start_date)
    if end_date:
        query = query.lte("reading_date", end_date)
    response = query.limit(limit).execute()
    return response.data or []


@app.route("/")
def index():
    records = fetch_records()
    latest = records[-1] if records else None
    return render_template("index.html", records=records, latest=latest)


@app.route("/api/data")
def api_data():
    """JSON feed used by the page's auto-refresh / date-filter JavaScript."""
    start_date = request.args.get("start_date") or None
    end_date = request.args.get("end_date") or None
    records = fetch_records(start_date, end_date)
    latest = records[-1] if records else None
    return jsonify({"records": records, "latest": latest})


@app.route("/export/csv")
def export_csv():
    start_date = request.args.get("start_date") or None
    end_date = request.args.get("end_date") or None
    records = fetch_records(start_date, end_date)

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Date", "Time", "Temperature (C)"])
    for r in records:
        writer.writerow([r.get("reading_date"), r.get("reading_time"), r.get("temperature")])

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=temperature_records.csv"},
    )


if __name__ == "__main__":
    app.run(debug=True, port=5000)
