"""Fill the history with the last 30 days. Run once by hand at setup.

Usage:
    python scripts/backfill.py            # last 30 days, ending yesterday
    python scripts/backfill.py --days 60

It makes one request per city for the whole period, and it is safe to run
again: existing rows for the same date and city are replaced, not duplicated.
"""

import argparse
from datetime import timedelta

from fetch import fetch_rows, load_cities, save, stop_if_too_many_failed, yesterday_ist


def main():
    parser = argparse.ArgumentParser(description="Backfill air quality history.")
    parser.add_argument("--days", type=int, default=30, help="how many days to fill (default 30)")
    days = parser.parse_args().days

    end = yesterday_ist()
    start = end - timedelta(days=days - 1)
    cities = load_cities()
    print(f"Backfilling {start} to {end} for {len(cities)} cities")
    rows, failed = fetch_rows(cities, start, end, timeout=60)
    stop_if_too_many_failed(cities, failed)
    save(rows)
    print(f"Saved {len(rows)} rows. Now run: python scripts/update_readme.py")


if __name__ == "__main__":
    main()
