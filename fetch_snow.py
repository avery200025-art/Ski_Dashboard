"""Fetch last week's snow for every resort from Open-Meteo into ski.db (table weekly_snow).

Source: Open-Meteo forecast API (free, no key), at each resort's mid-mountain
elevation so the model corrects temperature and snow for the real slope height.
For the 7 days before week_start: total snowfall (cm), mean daily high (C), and
the mean snow depth on the last day (cm). Run load_resorts.py first.
"""
import sqlite3
from datetime import date, timedelta
from pathlib import Path
from statistics import mean

import requests

from score import snow_score
from weeks import snow_window, week_start

DB_PATH = Path(__file__).with_name("ski.db")
URL = "https://api.open-meteo.com/v1/forecast"
# Weeks older than the forecast API keeps (about 3 months) come from its archive.
HISTORICAL_URL = "https://historical-forecast-api.open-meteo.com/v1/forecast"
RECENT_DAYS = 60
FIELDS = ("fresh_cm", "depth_cm", "mean_high_c")


def _window_values(times, values, days):
    by_day = dict(zip(times, values))
    vals = [by_day.get(d.isoformat()) for d in days]
    return None if any(v is None for v in vals) else vals


def parse(payload: dict, ws: date) -> dict:
    start, end = snow_window(ws)
    days = [date.fromordinal(o) for o in range(start.toordinal(), end.toordinal() + 1)]
    daily = payload["daily"]
    snow = _window_values(daily["time"], daily["snowfall_sum"], days)
    tmax = _window_values(daily["time"], daily["temperature_2m_max"], days)
    hourly = payload["hourly"]
    last = end.isoformat()
    depths = [v for t, v in zip(hourly["time"], hourly["snow_depth"])
              if t.startswith(last) and v is not None]
    return {
        "fresh_cm": None if snow is None else round(sum(snow), 1),
        "depth_cm": round(mean(depths) * 100, 1) if depths else None,
        "mean_high_c": None if tmax is None else round(mean(tmax), 1),
    }


def today() -> date:
    return date.today()


def fetch(resort: dict, ws: date) -> dict:
    start, end = snow_window(ws)
    url = URL if start >= today() - timedelta(days=RECENT_DAYS) else HISTORICAL_URL
    params = {
        "latitude": resort["lat"], "longitude": resort["lon"],
        "elevation": resort["elevation_m"],
        "daily": "snowfall_sum,temperature_2m_max", "hourly": "snow_depth",
        "start_date": start.isoformat(), "end_date": end.isoformat(), "timezone": "auto",
    }
    try:
        resp = requests.get(url, params=params, timeout=30)
        resp.raise_for_status()
        return parse(resp.json(), ws)
    except (requests.RequestException, KeyError, ValueError) as err:
        print(f"Warning: no snow data for {resort['resort']}: {err}")
        return dict.fromkeys(FIELDS)


def main(ws: date, db: Path = DB_PATH) -> int:
    with sqlite3.connect(db) as con:
        con.row_factory = sqlite3.Row
        resorts = [dict(r) for r in con.execute("SELECT * FROM resorts")]
    rows = []
    for r in resorts:
        d = fetch(r, ws)
        rows.append((ws.isoformat(), r["resort"], d["fresh_cm"], d["depth_cm"],
                     d["mean_high_c"], snow_score(d["fresh_cm"], d["depth_cm"], d["mean_high_c"])))
    with sqlite3.connect(db) as con:
        con.execute(
            """CREATE TABLE IF NOT EXISTS weekly_snow (week_start TEXT, resort TEXT,
                   fresh_cm REAL, depth_cm REAL, mean_high_c REAL, snow_score REAL,
                   PRIMARY KEY (week_start, resort))"""
        )
        # A failed re-run must not wipe data saved by an earlier, successful run.
        con.executemany("INSERT OR REPLACE INTO weekly_snow VALUES (?, ?, ?, ?, ?, ?)",
                        [r for r in rows if r[5] is not None])
        con.executemany("INSERT OR IGNORE INTO weekly_snow VALUES (?, ?, ?, ?, ?, ?)",
                        [r for r in rows if r[5] is None])
    n = sum(1 for row in rows if row[5] is not None)
    print(f"Snow: {n}/{len(rows)} resorts with data for week {ws}")
    return n


if __name__ == "__main__":
    main(week_start(date.today()))
