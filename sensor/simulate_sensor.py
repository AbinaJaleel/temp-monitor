"""
Part A - IoT Temperature Sensor Simulator

Generates a random temperature reading between 20C and 40C every
5 seconds and uploads it to a Supabase table. Runs until the user
stops it with Ctrl+C.

Setup:
    1. pip install -r ../requirements.txt
    2. Copy ../.env.example to ../.env and fill in your Supabase
       project URL and API key.
    3. Run the schema.sql script in the Supabase SQL editor once.
    4. python simulate_sensor.py
"""

import os
import random
import time
from datetime import datetime

from dotenv import load_dotenv
from supabase import Client, create_client

load_dotenv()

SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY")
TABLE_NAME = "temperature_readings"
INTERVAL_SECONDS = 5
TEMP_MIN_C = 20.0
TEMP_MAX_C = 40.0


def get_client() -> Client:
    if not SUPABASE_URL or not SUPABASE_KEY:
        raise RuntimeError(
            "SUPABASE_URL and SUPABASE_KEY must be set. "
            "Copy .env.example to .env and fill in your credentials."
        )
    return create_client(SUPABASE_URL, SUPABASE_KEY)


def generate_reading() -> dict:
    """Simulate one IoT sensor reading."""
    now = datetime.now()
    temperature = round(random.uniform(TEMP_MIN_C, TEMP_MAX_C), 1)
    return {
        "temperature": temperature,
        "reading_date": now.strftime("%Y-%m-%d"),
        "reading_time": now.strftime("%H:%M:%S"),
        "reading_timestamp": now.isoformat(),
    }


def upload_reading(client: Client, reading: dict) -> bool:
    """Insert one reading into the cloud database. Returns success flag."""
    try:
        client.table(TABLE_NAME).insert(reading).execute()
        return True
    except Exception as exc:  # noqa: BLE001 - want to keep the loop alive
        print(f"  -> Upload failed: {exc}")
        return False


def main() -> None:
    client = get_client()
    print("IoT Temperature Sensor Simulator")
    print(f"Generating a reading every {INTERVAL_SECONDS}s. Press Ctrl+C to stop.\n")

    try:
        while True:
            reading = generate_reading()
            success = upload_reading(client, reading)
            status = "Uploaded Successfully" if success else "Upload Failed"
            print(
                f"Temperature: {reading['temperature']}°C | "
                f"Time: {reading['reading_date']} {reading['reading_time']} | {status}"
            )
            time.sleep(INTERVAL_SECONDS)
    except KeyboardInterrupt:
        print("\nSensor simulator stopped by user.")


if __name__ == "__main__":
    main()
