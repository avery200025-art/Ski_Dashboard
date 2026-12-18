"""Load the hand-curated resort list (data/resorts.csv) into ski.db (table resorts).

Each resort has coordinates and a mid-mountain elevation for the weather lookup,
its English Wikipedia article title for pageviews, and the ISO-2 codes of the
countries most of its visitors come from ("markets"), whose holidays drive crowds.
"""
import csv
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).with_name("ski.db")
RESORTS_CSV = Path(__file__).with_name("data") / "resorts.csv"

COUNTRY_CODES = {
    "Canada": "CA", "United States": "US", "Switzerland": "CH", "France": "FR",
    "Austria": "AT", "Italy": "IT", "Japan": "JP", "Chile": "CL",
    "Argentina": "AR", "New Zealand": "NZ", "Australia": "AU",
}


def read_resorts(path: Path = RESORTS_CSV) -> list[dict]:
    rows = []
    with open(path, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            code = COUNTRY_CODES.get(r["country"])
            markets = [m.strip() for m in r["markets"].split(";") if m.strip()]
            if code is None:
                raise ValueError(f"{r['resort']}: no country code for {r['country']}")
            if code not in markets:
                raise ValueError(f"{r['resort']}: markets must include {code}")
            rows.append({
                "resort": r["resort"], "country": r["country"],
                "lat": float(r["lat"]), "lon": float(r["lon"]),
                "elevation_m": int(r["elevation_m"]), "wiki_title": r["wiki_title"],
                "markets": markets,
            })
    return rows


def main(db: Path = DB_PATH) -> int:
    rows = read_resorts()
    with sqlite3.connect(db) as con:
        con.execute("DROP TABLE IF EXISTS resorts")
        con.execute(
            """CREATE TABLE resorts (resort TEXT PRIMARY KEY, country TEXT, lat REAL,
                   lon REAL, elevation_m INTEGER, wiki_title TEXT, markets TEXT)"""
        )
        con.executemany(
            "INSERT INTO resorts VALUES (?, ?, ?, ?, ?, ?, ?)",
            [(r["resort"], r["country"], r["lat"], r["lon"], r["elevation_m"],
              r["wiki_title"], ";".join(r["markets"])) for r in rows],
        )
    return len(rows)


if __name__ == "__main__":
    n = main()
    print(f"Loaded {n} resorts into {DB_PATH.name}:resorts")
