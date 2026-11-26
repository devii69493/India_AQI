"""Fetch one day of air quality for every city and save it.

Usage:
    python scripts/fetch.py                  # yesterday (India time)
    python scripts/fetch.py --date 2026-11-25

Data comes from the Open-Meteo Air Quality API (no API key needed).
"""

import argparse
import csv
import json
import sys
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
CITIES_FILE = ROOT / "cities.json"
DATA_DIR = ROOT / "data"
DAILY_DIR = DATA_DIR / "daily"
ALL_FILE = DATA_DIR / "all.csv"
LATEST_FILE = DATA_DIR / "latest.json"

API_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
IST = timezone(timedelta(hours=5, minutes=30))

# Open-Meteo variable name -> our CSV column name (daily mean of each).
POLLUTANTS = {
    "pm2_5": "pm2_5",
    "pm10": "pm10",
    "nitrogen_dioxide": "no2",
    "sulphur_dioxide": "so2",
    "ozone": "o3",
    "carbon_monoxide": "co",
}
HOURLY_VARIABLES = list(POLLUTANTS) + ["us_aqi"]

COLUMNS = ["date", "city", "state", "pm2_5", "pm10", "no2", "so2", "o3", "co",
           "us_aqi_mean", "us_aqi_max", "category"]
NUMBER_COLUMNS = COLUMNS[3:11]

ATTEMPTS = 3            # tries per city
RETRY_WAIT = 5          # seconds between tries
PAUSE_BETWEEN_CITIES = 1  # seconds, to stay polite to a free API


# ---------- aggregation (pure functions, covered by the tests) ----------

def daily_mean(values):
    """Mean of the values that are present, to 1 decimal. None if all missing."""
    present = [v for v in values if v is not None]
    if not present:
        return None
    return round(sum(present) / len(present), 1)


def daily_max(values):
    """Highest value that is present, to 1 decimal. None if all missing."""
    present = [v for v in values if v is not None]
    if not present:
        return None
    return round(float(max(present)), 1)


def aqi_category(us_aqi):
    """US EPA category name for a US AQI value. Empty text if missing."""
    if us_aqi is None:
        return ""
    if us_aqi <= 50:
        return "Good"
    if us_aqi <= 100:
        return "Moderate"
    if us_aqi <= 150:
        return "Unhealthy for Sensitive Groups"
    if us_aqi <= 200:
        return "Unhealthy"
    if us_aqi <= 300:
        return "Very Unhealthy"
    return "Hazardous"


def split_by_day(hourly):
    """Turn the API's hourly block into {day: {variable: [values]}}."""
    days = {}
    for i, stamp in enumerate(hourly["time"]):
        day = stamp[:10]  # "2026-11-25T13:00" -> "2026-11-25"
        for variable in HOURLY_VARIABLES:
            values = hourly.get(variable) or []
            value = values[i] if i < len(values) else None
            days.setdefault(day, {}).setdefault(variable, []).append(value)
    return days


def summarise_day(day, city, values):
    """Reduce one city's hourly values for one day to a single row."""
    row = {"date": day, "city": city["name"], "state": city["state"]}
    for variable, column in POLLUTANTS.items():
        row[column] = daily_mean(values.get(variable, []))
    row["us_aqi_mean"] = daily_mean(values.get("us_aqi", []))
    row["us_aqi_max"] = daily_max(values.get("us_aqi", []))
    row["category"] = aqi_category(row["us_aqi_max"])
    return row


# ---------- fetching ----------

def load_cities():
    return json.loads(CITIES_FILE.read_text(encoding="utf-8"))


def yesterday_ist():
    return (datetime.now(IST) - timedelta(days=1)).date()


def fetch_hourly(city, start, end, timeout=30):
    """Ask the API for hourly values between two dates. Retries on failure."""
    params = {
        "latitude": city["latitude"],
        "longitude": city["longitude"],
        "hourly": ",".join(HOURLY_VARIABLES),
        "timezone": "Asia/Kolkata",
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
    }
    last_error = None
    for attempt in range(1, ATTEMPTS + 1):
        try:
            response = requests.get(API_URL, params=params, timeout=timeout)
            response.raise_for_status()
            return response.json()["hourly"]
        except (requests.RequestException, ValueError, KeyError) as error:
            last_error = error
            print(f"  {city['name']}: attempt {attempt} failed ({error})")
            if attempt < ATTEMPTS:
                time.sleep(RETRY_WAIT)
    raise RuntimeError(f"{city['name']} failed after {ATTEMPTS} attempts: {last_error}")


def fetch_rows(cities, start, end, timeout=30):
    """Fetch every city. Returns (rows, names of the cities that failed)."""
    rows, failed = [], []
    for index, city in enumerate(cities):
        if index:
            time.sleep(PAUSE_BETWEEN_CITIES)
        try:
            hourly = fetch_hourly(city, start, end, timeout)
        except RuntimeError as error:
            print(f"SKIPPED {error}")
            failed.append(city["name"])
            continue
        for day, values in sorted(split_by_day(hourly).items()):
            rows.append(summarise_day(day, city, values))
        print(f"ok  {city['name']}")
    return rows, failed


def stop_if_too_many_failed(cities, failed):
    """Exit with an error, before anything is written, if most cities failed."""
    if len(failed) > len(cities) / 2:
        sys.exit(f"ERROR: {len(failed)} of {len(cities)} cities failed. Nothing was written.")
    if failed:
        print(f"Warning: skipped {len(failed)} city/cities: {', '.join(failed)}")


# ---------- saving ----------

def to_text(value):
    """CSV cell: 1 decimal for numbers, empty for missing (never 0)."""
    if value is None:
        return ""
    if isinstance(value, (int, float)):
        return f"{value:.1f}"
    return str(value)


def read_csv(path):
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def write_csv(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def merge_rows(existing, new):
    """Add new rows to existing ones. A row with the same date and city
    replaces the old one, so running twice never creates duplicates."""
    merged = {(row["date"], row["city"]): row for row in existing}
    for row in new:
        merged[(row["date"], row["city"])] = {c: to_text(row.get(c)) for c in COLUMNS}
    return [merged[key] for key in sorted(merged)]


def to_json_row(row):
    """CSV text row -> JSON object with real numbers (null when missing)."""
    out = dict(row)
    for column in NUMBER_COLUMNS:
        out[column] = float(row[column]) if row[column] != "" else None
    return out


def write_latest(all_rows):
    """Rewrite latest.json from the newest day in the history."""
    newest = max(row["date"] for row in all_rows)
    cities = [to_json_row(row) for row in all_rows if row["date"] == newest]
    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if LATEST_FILE.exists():
        old = json.loads(LATEST_FILE.read_text(encoding="utf-8"))
        if old.get("date") == newest and old.get("cities") == cities:
            generated_at = old["generated_at"]  # nothing changed: keep the file identical
    latest = {"date": newest, "generated_at": generated_at, "cities": cities}
    LATEST_FILE.write_text(json.dumps(latest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def save(new_rows):
    """Update all.csv, the daily files for the dates touched, and latest.json."""
    all_rows = merge_rows(read_csv(ALL_FILE), new_rows)
    write_csv(ALL_FILE, all_rows)
    for day in sorted({row["date"] for row in new_rows}):
        write_csv(DAILY_DIR / f"{day}.csv", [r for r in all_rows if r["date"] == day])
    write_latest(all_rows)
    return all_rows


def main():
    parser = argparse.ArgumentParser(description="Fetch one day of air quality data.")
    parser.add_argument("--date", type=date.fromisoformat, default=None,
                        help="day to fetch as YYYY-MM-DD (default: yesterday in India)")
    day = parser.parse_args().date or yesterday_ist()

    cities = load_cities()
    print(f"Fetching {day} for {len(cities)} cities")
    rows, failed = fetch_rows(cities, day, day)
    stop_if_too_many_failed(cities, failed)
    save(rows)
    print(f"Saved {len(rows)} rows for {day}")


if __name__ == "__main__":
    main()
