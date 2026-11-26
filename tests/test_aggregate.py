"""Tests for the aggregation logic. Run with:  python -m unittest discover tests"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from fetch import (aqi_category, daily_max, daily_mean, merge_rows, split_by_day,
                   summarise_day, to_text)
from update_readme import END, START, replace_between_markers

CITY = {"name": "Delhi", "state": "Delhi", "latitude": 28.6, "longitude": 77.2}


class DailyMeanTests(unittest.TestCase):
    def test_mean_of_values(self):
        self.assertEqual(daily_mean([10, 20, 30]), 20.0)

    def test_mean_is_rounded_to_one_decimal(self):
        self.assertEqual(daily_mean([1, 2, 2]), 1.7)

    def test_mean_ignores_missing_values(self):
        self.assertEqual(daily_mean([10, None, 20]), 15.0)

    def test_mean_of_nothing_is_missing_not_zero(self):
        self.assertIsNone(daily_mean([None, None]))
        self.assertIsNone(daily_mean([]))

    def test_real_zero_is_kept(self):
        self.assertEqual(daily_mean([0, 0]), 0.0)


class DailyMaxTests(unittest.TestCase):
    def test_max_of_values(self):
        self.assertEqual(daily_max([160, 190, 171]), 190.0)

    def test_max_ignores_missing_values(self):
        self.assertEqual(daily_max([None, 42, None]), 42.0)

    def test_max_of_nothing_is_missing(self):
        self.assertIsNone(daily_max([None]))


class CategoryTests(unittest.TestCase):
    def test_boundaries(self):
        expected = {
            0: "Good", 50: "Good",
            51: "Moderate", 100: "Moderate",
            101: "Unhealthy for Sensitive Groups", 150: "Unhealthy for Sensitive Groups",
            151: "Unhealthy", 200: "Unhealthy",
            201: "Very Unhealthy", 300: "Very Unhealthy",
            301: "Hazardous", 500: "Hazardous",
        }
        for aqi, name in expected.items():
            self.assertEqual(aqi_category(aqi), name, aqi)

    def test_missing_aqi_has_no_category(self):
        self.assertEqual(aqi_category(None), "")


class SummariseTests(unittest.TestCase):
    def hourly(self):
        return {
            "time": ["2026-11-24T23:00", "2026-11-25T00:00", "2026-11-25T01:00"],
            "pm2_5": [99.0, 10.0, 20.0],
            "pm10": [99.0, None, 30.0],
            "nitrogen_dioxide": [99.0, None, None],
            "sulphur_dioxide": [99.0, 1.0, 2.0],
            "ozone": [99.0, 3.0, 4.0],
            "carbon_monoxide": [99.0, 100.0, 300.0],
            "us_aqi": [500, 140, 151],
        }

    def test_hours_are_grouped_by_day(self):
        days = split_by_day(self.hourly())
        self.assertEqual(sorted(days), ["2026-11-24", "2026-11-25"])
        self.assertEqual(days["2026-11-25"]["pm2_5"], [10.0, 20.0])

    def test_one_row_per_city_per_day(self):
        days = split_by_day(self.hourly())
        row = summarise_day("2026-11-25", CITY, days["2026-11-25"])
        self.assertEqual(row["date"], "2026-11-25")
        self.assertEqual(row["city"], "Delhi")
        self.assertEqual(row["pm2_5"], 15.0)
        self.assertEqual(row["pm10"], 30.0)      # one hour missing
        self.assertIsNone(row["no2"])            # every hour missing
        self.assertEqual(row["co"], 200.0)
        self.assertEqual(row["us_aqi_mean"], 145.5)
        self.assertEqual(row["us_aqi_max"], 151.0)
        self.assertEqual(row["category"], "Unhealthy")  # from the max, not the mean

    def test_variable_absent_from_response(self):
        hourly = {"time": ["2026-11-25T00:00"], "pm2_5": [5.0]}
        row = summarise_day("2026-11-25", CITY, split_by_day(hourly)["2026-11-25"])
        self.assertEqual(row["pm2_5"], 5.0)
        self.assertIsNone(row["us_aqi_max"])
        self.assertEqual(row["category"], "")


class SavingTests(unittest.TestCase):
    def test_missing_value_is_an_empty_cell(self):
        self.assertEqual(to_text(None), "")
        self.assertEqual(to_text(0.0), "0.0")
        self.assertEqual(to_text(12.34), "12.3")

    def test_same_date_and_city_is_replaced_not_duplicated(self):
        row = summarise_day("2026-11-25", CITY, {"pm2_5": [10.0], "us_aqi": [40]})
        once = merge_rows([], [row])
        newer = dict(row, pm2_5=99.0)
        twice = merge_rows(once, [newer])
        self.assertEqual(len(twice), 1)
        self.assertEqual(twice[0]["pm2_5"], "99.0")

    def test_other_dates_are_kept_and_sorted(self):
        a = summarise_day("2026-11-25", CITY, {"us_aqi": [40]})
        b = summarise_day("2026-11-24", CITY, {"us_aqi": [60]})
        rows = merge_rows(merge_rows([], [a]), [b])
        self.assertEqual([r["date"] for r in rows], ["2026-11-24", "2026-11-25"])


class ReadmeTests(unittest.TestCase):
    def test_only_text_between_markers_changes(self):
        text = f"# Title\n\nintro\n\n{START}\nold table\n{END}\n\nfooter\n"
        new = replace_between_markers(text, "new table")
        self.assertEqual(new, f"# Title\n\nintro\n\n{START}\nnew table\n{END}\n\nfooter\n")

    def test_missing_markers_is_an_error(self):
        with self.assertRaises(ValueError):
            replace_between_markers("no markers here", "table")


if __name__ == "__main__":
    unittest.main()
