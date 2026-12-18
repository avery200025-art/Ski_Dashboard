"""Find every country with a ski area on Wikipedia's six continent lists, add the
counts from ski_resorts where they exist, and load monthly temperatures.

Writes two tables in ski.db: world_ski and world_temps.
Run scrape.py first.
"""
import sqlite3
import time
from pathlib import Path

import requests
from bs4 import BeautifulSoup

from load_temps import ISO3, URL

PAGE = "https://en.wikipedia.org/api/rest_v1/page/html/List_of_ski_areas_and_resorts_in_{}"
CONTINENTS = ["Africa", "Asia", "Europe", "North_America", "Oceania", "South_America"]
HEADERS = {"User-Agent": "ski-areas-quarto-demo/1.0 (educational script)"}
SKIP = {"References", "Israeli-occupied territories"}  # not countries

EXTRA = {
    "Albania": "ALB", "Algeria": "DZA", "Argentina": "ARG", "Armenia": "ARM",
    "Australia": "AUS", "Azerbaijan": "AZE", "Belarus": "BLR", "Belgium": "BEL",
    "Bolivia": "BOL", "Brazil": "BRA", "Chile": "CHL", "Croatia": "HRV", "Cyprus": "CYP",
    "Denmark": "DNK", "Estonia": "EST", "Georgia": "GEO", "Greenland": "GRL",
    "Hungary": "HUN", "Iceland": "ISL", "India": "IND", "Indonesia": "IDN",
    "Kazakhstan": "KAZ", "Kosovo": "XKX", "Latvia": "LVA", "Lebanon": "LBN",
    "Lesotho": "LSO", "Liechtenstein": "LIE", "Lithuania": "LTU", "Mexico": "MEX",
    "Mongolia": "MNG", "Montenegro": "MNE", "Morocco": "MAR", "North Korea": "PRK",
    "North Macedonia": "MKD", "Pakistan": "PAK", "Portugal": "PRT", "South Africa": "ZAF",
    "South Korea": "KOR", "Syria": "SYR", "Tajikistan": "TJK", "Turkmenistan": "TKM",
    "United Arab Emirates": "ARE", "Uzbekistan": "UZB", "Venezuela": "VEN",
}
CODES = {**ISO3, **EXTRA}


def listed_countries() -> set[str]:
    found = set()
    for continent in CONTINENTS:
        resp = requests.get(PAGE.format(continent), headers=HEADERS, timeout=60)
        resp.raise_for_status()
        for h2 in BeautifulSoup(resp.text, "html.parser").find_all("h2"):
            name = h2.get_text(strip=True).split(" (")[0]
            if name not in SKIP:
                found.add(name)
        time.sleep(1)
    return found


def main() -> None:
    db = Path(__file__).with_name("ski.db")
    with sqlite3.connect(db) as con:
        counts = {r[0]: r[1:] for r in con.execute("SELECT * FROM ski_resorts")}
    countries = sorted(listed_countries() | set(counts))
    unknown = [c for c in countries if c not in CODES]
    if unknown:
        raise RuntimeError(f"No country code for: {unknown}")

    resp = requests.get(URL.format(codes=",".join(CODES[c] for c in countries)), timeout=120)
    resp.raise_for_status()
    data = resp.json()["data"]

    temps = [(c, int(k[-2:]), v, round(v * 9 / 5 + 32, 2))
             for c in countries for k, v in sorted(data.get(CODES[c], {}).items())]
    with sqlite3.connect(db) as con:
        con.execute("DROP TABLE IF EXISTS world_ski")
        con.execute("DROP TABLE IF EXISTS world_temps")
        con.execute("""CREATE TABLE world_ski (country TEXT PRIMARY KEY, iso3 TEXT,
            resorts INTEGER, slopes_km INTEGER, ski_lifts INTEGER)""")
        con.execute("""CREATE TABLE world_temps (country TEXT, month_num INTEGER,
            avg_temp_c REAL, avg_temp_f REAL, PRIMARY KEY (country, month_num))""")
        con.executemany("INSERT INTO world_ski VALUES (?,?,?,?,?)",
                        [(c, CODES[c], *counts.get(c, (None, None, None))) for c in countries])
        con.executemany("INSERT INTO world_temps VALUES (?,?,?,?)", temps)
    no_temps = [c for c in countries if CODES[c] not in data]
    print(f"{len(countries)} countries, {len(counts)} with counts, no temperatures: {no_temps}")


if __name__ == "__main__":
    main()
