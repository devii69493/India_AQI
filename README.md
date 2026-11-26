# India Air Quality Daily

A free, self-updating dataset of daily air quality for 20 major Indian cities, as plain CSV and JSON.

[![Daily update](https://github.com/devii69493/India_AQI/actions/workflows/update.yml/badge.svg)](https://github.com/devii69493/India_AQI/actions/workflows/update.yml)
[![Last commit](https://img.shields.io/github/last-commit/devii69493/India_AQI)](https://github.com/devii69493/India_AQI/commits/main)
[![Licence: MIT](https://img.shields.io/badge/licence-MIT-blue.svg)](LICENSE)

## Latest readings

<!-- AQI-TABLE:START -->
**Data date: 2026-11-25** (India time), sorted worst to best.

| # | City | State | PM2.5 | PM10 | US AQI (mean) | US AQI (max) | Category |
|--:|------|-------|------:|-----:|--------------:|-------------:|----------|
| 1 | Mumbai | Maharashtra | 58.6 | 61.3 | 171.5 | 220.0 | Very Unhealthy |
| 2 | Patna | Bihar | 123.4 | 126.4 | 189.6 | 198.0 | Unhealthy |
| 3 | Kolkata | West Bengal | 116.9 | 120.5 | 176.1 | 192.0 | Unhealthy |
| 4 | Delhi | Delhi | 113.2 | 116.1 | 175.6 | 190.0 | Unhealthy |
| 5 | Lucknow | Uttar Pradesh | 101.0 | 103.1 | 177.0 | 182.0 | Unhealthy |
| 6 | Kanpur | Uttar Pradesh | 87.4 | 90.2 | 166.9 | 172.0 | Unhealthy |
| 7 | Chandigarh | Chandigarh | 84.7 | 86.9 | 162.6 | 170.0 | Unhealthy |
| 8 | Kochi | Kerala | 26.6 | 27.1 | 130.6 | 161.0 | Unhealthy |
| 9 | Bhubaneswar | Odisha | 63.8 | 65.6 | 131.1 | 155.0 | Unhealthy |
| 10 | Indore | Madhya Pradesh | 52.0 | 55.9 | 133.7 | 143.0 | Unhealthy for Sensitive Groups |
| 11 | Jaipur | Rajasthan | 47.2 | 49.6 | 128.9 | 135.0 | Unhealthy for Sensitive Groups |
| 12 | Bhopal | Madhya Pradesh | 41.2 | 44.9 | 123.6 | 132.0 | Unhealthy for Sensitive Groups |
| 13 | Ahmedabad | Gujarat | 46.9 | 49.0 | 112.9 | 126.0 | Unhealthy for Sensitive Groups |
| 14 | Pune | Maharashtra | 36.6 | 37.8 | 101.3 | 110.0 | Unhealthy for Sensitive Groups |
| 15 | Nagpur | Maharashtra | 38.3 | 41.3 | 100.5 | 106.0 | Unhealthy for Sensitive Groups |
| 16 | Guwahati | Assam | 37.6 | 38.4 | 102.1 | 105.0 | Unhealthy for Sensitive Groups |
| 17 | Visakhapatnam | Andhra Pradesh | 37.6 | 40.6 | 84.9 | 103.0 | Unhealthy for Sensitive Groups |
| 18 | Hyderabad | Telangana | 9.0 | 9.6 | 61.8 | 77.0 | Moderate |
| 19 | Chennai | Tamil Nadu | 7.0 | 10.1 | 29.0 | 38.0 | Good |
| 20 | Bengaluru | Karnataka | 5.5 | 5.8 | 34.1 | 36.0 | Good |
<!-- AQI-TABLE:END -->

PM2.5 and PM10 are daily means in µg/m³. The category comes from the highest hourly US AQI of the day.

## How to use the data

No key and no signup. Download straight from these URLs:

- Full history: `https://raw.githubusercontent.com/devii69493/India_AQI/main/data/all.csv`
- Most recent day: `https://raw.githubusercontent.com/devii69493/India_AQI/main/data/latest.json`
- One day: `https://raw.githubusercontent.com/devii69493/India_AQI/main/data/daily/YYYY-MM-DD.csv`

Python (pandas):

```python
import pandas as pd
df = pd.read_csv("https://raw.githubusercontent.com/devii69493/India_AQI/main/data/all.csv")
print(df[df["city"] == "Delhi"].tail())
```

JavaScript (fetch):

```javascript
const url = "https://raw.githubusercontent.com/devii69493/India_AQI/main/data/latest.json";
const latest = await (await fetch(url)).json();
console.log(latest.date, latest.cities[0]);
```

## Column guide

The daily files and `all.csv` share the same columns. There is one row per city per day.

| Column | Meaning | Unit |
|--------|---------|------|
| `date` | Day the readings cover, India time (IST) | YYYY-MM-DD |
| `city` | City name | text |
| `state` | State or union territory | text |
| `pm2_5` | Daily mean PM2.5 | µg/m³ |
| `pm10` | Daily mean PM10 | µg/m³ |
| `no2` | Daily mean nitrogen dioxide | µg/m³ |
| `so2` | Daily mean sulphur dioxide | µg/m³ |
| `o3` | Daily mean ozone | µg/m³ |
| `co` | Daily mean carbon monoxide | µg/m³ |
| `us_aqi_mean` | Mean of hourly US AQI | index |
| `us_aqi_max` | Highest hourly US AQI | index |
| `category` | Category from `us_aqi_max` | text |

Values are rounded to 1 decimal place. An empty cell means the value was missing; missing data is never written as 0. `latest.json` holds the same fields as a list of city objects under `cities` (missing values are `null`), plus a top-level `date` and a `generated_at` timestamp.

| `us_aqi_max` | `category` |
|--------------|------------|
| 0 to 50 | Good |
| 51 to 100 | Moderate |
| 101 to 150 | Unhealthy for Sensitive Groups |
| 151 to 200 | Unhealthy |
| 201 to 300 | Very Unhealthy |
| 301 and above | Hazardous |

## How it works

Every day at 06:47 India time, a GitHub Actions workflow runs `scripts/fetch.py`. It asks the Open-Meteo Air Quality API for yesterday's 24 hourly values for each city in `cities.json` and reduces them to one row per city. The row is saved to a new daily file, added to `all.csv`, and written to `latest.json`. Then `scripts/update_readme.py` rebuilds the table above, and the workflow commits the result only if something changed.

## Add your city

1. Fork this repo.
2. Add a line to `cities.json` with the city's `name`, `state`, `latitude` and `longitude`.
3. Fill in its history and refresh the table:

```bash
pip install -r requirements.txt
python scripts/backfill.py
python scripts/update_readme.py
```

4. Commit and push. Then follow [SETUP.md](SETUP.md) so the daily workflow can run in your fork.

## Limitations and credit

Please read these before using the numbers:

- **The values are modelled, not measured.** They come from the Copernicus CAMS atmospheric model, not from ground monitors. They are good for trends and for comparing cities, not for street-level accuracy.
- **The AQI is the US AQI, not India's National AQI.** The numbers and categories will not match the CPCB figures reported in Indian news.

Data by [Open-Meteo](https://open-meteo.com/) ([Air Quality API](https://open-meteo.com/en/docs/air-quality-api)), free for non-commercial use and licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The underlying model data is from the [Copernicus Atmosphere Monitoring Service (CAMS)](https://atmosphere.copernicus.eu/). The files in `data/` are shared under the same CC BY 4.0 licence; the code is under the [MIT licence](LICENSE).
