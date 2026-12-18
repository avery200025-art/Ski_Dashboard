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
from datetime import date
from pathlib import Path

import requests

from weeks import holiday_window

DB_PATH = Path(__file__).with_name("ski.db")
PEAKS_CSV = Path(__file__).with_name("data") / "peak_periods.csv"
NAGER = "https://date.nager.at/api/v3/PublicHolidays/{year}/{code}"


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
