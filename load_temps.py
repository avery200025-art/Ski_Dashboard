"""Load average monthly temperature (1991-2020, ERA5) for every country in
ski_resorts into ski.db (table country_temps).

Source: World Bank Climate Change Knowledge Portal API.
Values are averages over each whole country, not at ski resorts.
"""
import sqlite3
from pathlib import Path

import requests

ISO3 = {
    "Andorra": "AND", "Austria": "AUT", "Bosnia and Herzegovina": "BIH", "Bulgaria": "BGR",
    "Canada": "CAN", "China": "CHN", "Czech Republic": "CZE", "Finland": "FIN",
    "France": "FRA", "Germany": "DEU", "Greece": "GRC", "Iran": "IRN", "Italy": "ITA",
    "Japan": "JPN", "Kyrgyzstan": "KGZ", "Netherlands": "NLD", "New Zealand": "NZL",
    "Norway": "NOR", "Poland": "POL", "Romania": "ROU", "Russia": "RUS", "Serbia": "SRB",
    "Slovakia": "SVK", "Slovenia": "SVN", "Spain": "ESP", "Sweden": "SWE",
    "Switzerland": "CHE", "Turkey": "TUR", "Ukraine": "UKR", "United Kingdom": "GBR",
    "United States": "USA",
}
MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]
URL = ("https://cckpapi.worldbank.org/cckp/v1/era5-x0.25_climatology_tas_climatology_monthly_"
       "1991-2020_mean_historical_era5_x0.25_mean/{codes}?_format=json")


def main() -> None:
    db = Path(__file__).with_name("ski.db")
    with sqlite3.connect(db) as con:
        countries = [r[0] for r in con.execute("SELECT country FROM ski_resorts")]
    missing = [c for c in countries if c not in ISO3]
    if missing:
        raise RuntimeError(f"No country code for: {missing}")

    resp = requests.get(URL.format(codes=",".join(ISO3[c] for c in countries)), timeout=90)
    resp.raise_for_status()
    data = resp.json()["data"]

    rows = []
    for country in countries:
        values = data[ISO3[country]]
        if len(values) != 12:
            raise RuntimeError(f"{country}: expected 12 months, got {len(values)}")
        for key, temp_c in sorted(values.items()):
            num = int(key[-2:])
            rows.append((country, num, MONTHS[num - 1], temp_c, round(temp_c * 9 / 5 + 32, 2)))

    with sqlite3.connect(db) as con:
        con.execute("DROP TABLE IF EXISTS country_temps")
        con.execute("""CREATE TABLE country_temps (country TEXT, month_num INTEGER, month TEXT,
            avg_temp_c REAL, avg_temp_f REAL, PRIMARY KEY (country, month_num))""")
        con.executemany("INSERT INTO country_temps VALUES (?,?,?,?,?)", rows)
    print(f"Loaded {len(rows)} rows for {len(countries)} countries")


if __name__ == "__main__":
    main()
