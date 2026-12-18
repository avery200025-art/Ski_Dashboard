"""Estimate how crowded each resort will be this week into ski.db (table weekly_crowd).

Sources:
- data/peak_periods.csv: hand-entered peak holiday periods per source market.
- Nager.Date public holidays API (free, no key): national public holidays.
- Wikimedia pageviews API: the resort's English Wikipedia views last week
  compared with the same weeks one year earlier.

Holiday pressure = 100 if the week overlaps a peak period in any of the
resort's markets, else 50 if any market has a national public holiday that
week, else 0. Run load_resorts.py first.
"""
import csv
import sqlite3
import time
from datetime import date
from pathlib import Path
from urllib.parse import quote

import requests

from scrape import HEADERS
from score import crowd_score, interest_score
from weeks import baseline_window, holiday_window, snow_window, week_start

DB_PATH = Path(__file__).with_name("ski.db")
PEAKS_CSV = Path(__file__).with_name("data") / "peak_periods.csv"
NAGER = "https://date.nager.at/api/v3/PublicHolidays/{year}/{code}"
PAGEVIEWS = ("https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/"
             "en.wikipedia/all-access/user/{title}/daily/{start}/{end}")


def read_peaks(path: Path = PEAKS_CSV) -> list[dict]:
    with open(path, encoding="utf-8", newline="") as f:
        return [{"market": r["market"], "period": r["period"],
                 "start": date.fromisoformat(r["start"]), "end": date.fromisoformat(r["end"])}
                for r in csv.DictReader(f)]


def holiday_years(ws: date) -> set[int]:
    start, end = holiday_window(ws)
    return {start.year, end.year}


def parse_nager(payload: list) -> list[tuple[date, str]]:
    return [(date.fromisoformat(h["date"]), h["name"]) for h in payload if h.get("global")]


def public_holidays(code: str, years, cache: dict) -> list[tuple[date, str]]:
    found = []
    for year in sorted(years):
        key = (code, year)
        if key not in cache:
            try:
                resp = requests.get(NAGER.format(year=year, code=code), timeout=30)
                resp.raise_for_status()
                cache[key] = parse_nager(resp.json())
            except (requests.RequestException, ValueError, KeyError, TypeError) as err:
                print(f"Warning: no public holidays for {code} {year}: {err}")
                cache[key] = []
        found += cache[key]
    return found


def _group(pairs: list[tuple[str, str]], markets: list[str]) -> str:
    """[(label, market)] -> 'label (m1, m2); label2 (m3)' in first-seen label order."""
    order: dict[str, list[str]] = {}
    for label, m in pairs:
        order.setdefault(label, [])
        if m not in order[label]:
            order[label].append(m)
    return "; ".join(
        f"{label} ({', '.join(sorted(ms, key=markets.index))})" for label, ms in order.items()
    )


def holiday_pressure(markets: list[str], peaks: list[dict],
                     public: dict[str, list[tuple[date, str]]], ws: date) -> tuple[int, str]:
    start, end = holiday_window(ws)
    hits = [(p["period"], p["market"]) for p in peaks
            if p["market"] in markets and p["start"] <= end and p["end"] >= start]
    if hits:
        return 100, "peak: " + _group(hits, markets)
    pub = [(name, m) for m in markets for d, name in public.get(m, []) if start <= d <= end]
    if pub:
        return 50, "public holiday: " + _group(pub, markets)
    return 0, ""


def views(title: str, start: date, end: date):
    """Total English Wikipedia views (people, not bots) from start to end inclusive."""
    url = PAGEVIEWS.format(title=quote(title.replace(" ", "_"), safe=""),
                           start=start.strftime("%Y%m%d"), end=end.strftime("%Y%m%d"))
    try:
        for attempt in range(4):  # Wikimedia rate-limits bursts with 429: back off and retry
            time.sleep(0.5 if attempt == 0 else 5 * 2 ** attempt)
            resp = requests.get(url, headers=HEADERS, timeout=30)
            if resp.status_code != 429:
                break
        resp.raise_for_status()
        items = resp.json()["items"]
        days = (end - start).days + 1
        if len(items) < days:  # Wikimedia publishes daily data with a lag
            print(f"Warning: only {len(items)}/{days} days of pageviews for {title}")
            return None
        return sum(item["views"] for item in items)
    except (requests.RequestException, ValueError, KeyError, TypeError) as err:
        print(f"Warning: no pageviews for {title}: {err}")
        return None


def main(ws: date, db: Path = DB_PATH) -> int:
    with sqlite3.connect(db) as con:
        con.row_factory = sqlite3.Row
        resorts = [dict(r) for r in con.execute("SELECT * FROM resorts")]
    peaks = read_peaks()
    years = holiday_years(ws)
    cache: dict = {}
    rows, no_views = [], []
    for r in resorts:
        markets = r["markets"].split(";")
        public = {m: public_holidays(m, years, cache) for m in markets}
        holiday, reason = holiday_pressure(markets, peaks, public, ws)
        v7 = views(r["wiki_title"], *snow_window(ws))
        total = views(r["wiki_title"], *baseline_window(ws))
        baseline = None if total is None else total / 5
        interest = interest_score(v7, baseline)
        if not v7:
            no_views.append(r["resort"])
        rows.append((ws.isoformat(), r["resort"], holiday, reason, v7, baseline,
                     interest, crowd_score(holiday, interest)))
    with sqlite3.connect(db) as con:
        con.execute(
            """CREATE TABLE IF NOT EXISTS weekly_crowd (week_start TEXT, resort TEXT,
                   holiday_score INTEGER, holiday_reason TEXT, views_7d INTEGER,
                   views_baseline REAL, interest_score REAL, crowd_score REAL,
                   PRIMARY KEY (week_start, resort))"""
        )
        # A failed re-run must not wipe data saved by an earlier, successful run.
        con.executemany("INSERT OR REPLACE INTO weekly_crowd VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                        [r for r in rows if r[7] is not None])
        con.executemany("INSERT OR IGNORE INTO weekly_crowd VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                        [r for r in rows if r[7] is None])
    if no_views:
        print(f"Warning: no pageviews for {', '.join(no_views)}; "
              "check wiki_title in data/resorts.csv")
    n = sum(1 for row in rows if row[7] is not None)
    print(f"Crowds: {n}/{len(rows)} resorts with data for week {ws}")
    return n


if __name__ == "__main__":
    main(week_start(date.today()))
