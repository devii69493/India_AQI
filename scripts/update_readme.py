"""Rebuild the latest-readings table in README.md from data/latest.json.

Only the text between the two AQI-TABLE markers is rewritten.
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
README = ROOT / "README.md"
LATEST_FILE = ROOT / "data" / "latest.json"

START = "<!-- AQI-TABLE:START -->"
END = "<!-- AQI-TABLE:END -->"


def cell(value):
    return "–" if value is None else f"{value:.1f}"


def build_table(latest):
    """Markdown table of all cities, worst to best by us_aqi_max."""
    cities = sorted(
        latest["cities"],
        key=lambda c: (c["us_aqi_max"] is None, -(c["us_aqi_max"] or 0), c["city"]),
    )
    lines = [
        f"**Data date: {latest['date']}** (India time), sorted worst to best.",
        "",
        "| # | City | State | PM2.5 | PM10 | US AQI (mean) | US AQI (max) | Category |",
        "|--:|------|-------|------:|-----:|--------------:|-------------:|----------|",
    ]
    for rank, c in enumerate(cities, start=1):
        lines.append(
            f"| {rank} | {c['city']} | {c['state']} | {cell(c['pm2_5'])} | {cell(c['pm10'])} "
            f"| {cell(c['us_aqi_mean'])} | {cell(c['us_aqi_max'])} | {c['category'] or '–'} |"
        )
    return "\n".join(lines)


def replace_between_markers(text, table):
    """Swap the text between the markers, leaving everything else untouched."""
    if START not in text or END not in text:
        raise ValueError(f"README.md must contain {START} and {END}")
    before, rest = text.split(START, 1)
    _, after = rest.split(END, 1)
    return f"{before}{START}\n{table}\n{END}{after}"


def main():
    if not LATEST_FILE.exists():
        sys.exit("data/latest.json not found. Run scripts/fetch.py first.")
    latest = json.loads(LATEST_FILE.read_text(encoding="utf-8"))
    old = README.read_text(encoding="utf-8")
    new = replace_between_markers(old, build_table(latest))
    if new != old:
        README.write_text(new, encoding="utf-8")
    print(f"README table is up to date for {latest['date']}")


if __name__ == "__main__":
    main()
