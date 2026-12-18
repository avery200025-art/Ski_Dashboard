"""Scrape the 'ski resorts by country' table (id="mwQw") from Wikipedia
and load it into a SQLite database.

Note: the id "mwQw" is a Parsoid element id. It only appears in the
Parsoid HTML served by Wikipedia's REST API, not in the regular
/wiki/ page HTML, so we fetch from the REST endpoint.
"""

import sqlite3
from pathlib import Path

import requests
from bs4 import BeautifulSoup

URL = "https://en.wikipedia.org/api/rest_v1/page/html/List_of_ski_areas_and_resorts"
TARGET_ID = "mwQw"
DB_PATH = Path(__file__).with_name("ski.db")
HEADERS = {"User-Agent": "ski-areas-quarto-demo/1.0 (educational script)"}


def to_int(text: str):
    """'1,291' -> 1291; blank -> None."""
    text = text.strip().replace(",", "")
    return int(text) if text.isdigit() else None


def scrape() -> list[tuple]:
    resp = requests.get(URL, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    node = soup.find(id=TARGET_ID)
    if node is None:
        raise RuntimeError(f'No element with id="{TARGET_ID}" found')

    rows = []
    for tr in node.find_all("tr"):
        cells = [c.get_text(" ", strip=True) for c in tr.find_all(["td", "th"])]
        if len(cells) < 2 or cells[0] == "Country":  # skip header row
            continue
        cells += [""] * (4 - len(cells))  # pad short rows (e.g. Norway)
        country, resorts, slopes_km, lifts = cells[:4]
        rows.append((country, to_int(resorts), to_int(slopes_km), to_int(lifts)))
    return rows


def load(rows: list[tuple]) -> None:
    with sqlite3.connect(DB_PATH) as con:
        con.execute("DROP TABLE IF EXISTS ski_resorts")
        con.execute(
            """CREATE TABLE ski_resorts (
                   country    TEXT PRIMARY KEY,
                   resorts    INTEGER,
                   slopes_km  INTEGER,
                   ski_lifts  INTEGER
               )"""
        )
        con.executemany("INSERT INTO ski_resorts VALUES (?, ?, ?, ?)", rows)


if __name__ == "__main__":
    data = scrape()
    load(data)
    print(f"Loaded {len(data)} rows into {DB_PATH.name}:ski_resorts")
