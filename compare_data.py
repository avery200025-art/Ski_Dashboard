"""Load Canadian resort stats into ski.db (table canada_resorts).

Values were transcribed by hand on 2026-12-08 from each resort's English
Wikipedia infobox, except where noted. SKI rank = SKI Magazine 2027 West list,
as reported by SnowBrains.
"""
import sqlite3
from pathlib import Path

# resort, province, acres, trails, lifts, vertical_m, ski_rank_2027
ROWS = [
    ("Whistler Blackcomb", "BC", 8171, 241, 36, 1565, 8),
    ("Sun Peaks", "BC", 4270, 144, 13, 882, None),
    ("Lake Louise", "AB", 4200, 145, 13, 991, 2),
    ("Kicking Horse", "BC", 3486, 129, 5, 1315, None),
    ("Banff Sunshine", "AB", 3361, 137, 12, 1070, 1),
    ("Revelstoke", "BC", 3121, 40, 5, 1713, None),
    ("Big White", "BC", 2765, 119, 16, 777, None),
    ("Mont Tremblant", "QC", 625, 102, 15, 645, None),
]

with sqlite3.connect(Path(__file__).with_name("ski.db")) as con:
    con.execute("DROP TABLE IF EXISTS canada_resorts")
    con.execute("""CREATE TABLE canada_resorts (resort TEXT PRIMARY KEY, province TEXT,
        acres INTEGER, trails INTEGER, lifts INTEGER, vertical_m INTEGER, ski_rank_2027 INTEGER)""")
    con.executemany("INSERT INTO canada_resorts VALUES (?,?,?,?,?,?,?)", ROWS)
print(f"Loaded {len(ROWS)} resorts")
