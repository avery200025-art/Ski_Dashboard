"""Scrape every row of the Whistler Blackcomb infobox and its other tables
from Wikipedia into ski.db (table whistler_facts)."""
import re
import sqlite3
from pathlib import Path

import requests
from bs4 import BeautifulSoup

URL = "https://en.wikipedia.org/api/rest_v1/page/html/Whistler_Blackcomb"
HEADERS = {"User-Agent": "ski-areas-quarto-demo/1.0 (educational script)"}


def clean(node) -> str:
    for junk in node.select("style, sup.reference"):
        junk.decompose()
    items = [li.get_text(" ", strip=True) for li in node.find_all("li")]
    text = "; ".join(items) if items else node.get_text(" ", strip=True)
    text = re.sub(r"\s+", " ", text.replace("\ufeff", "")).strip()
    return text


def main() -> None:
    resp = requests.get(URL, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    box = BeautifulSoup(resp.text, "html.parser").select_one("table.infobox")
    if box is None:
        raise RuntimeError("Infobox not found")

    rows = []
    for tr in box.find_all("tr"):
        th, td = tr.find("th"), tr.find("td")
        if th and td:
            rows.append((clean(th), clean(td)))

    with sqlite3.connect(Path(__file__).with_name("ski.db")) as con:
        con.execute("DROP TABLE IF EXISTS whistler_facts")
        con.execute("CREATE TABLE whistler_facts (item TEXT, value TEXT)")
        con.executemany("INSERT INTO whistler_facts VALUES (?, ?)", rows)
    for row in rows:
        print(row)


if __name__ == "__main__":
    main()
