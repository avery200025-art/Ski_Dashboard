# Ski Dashboard

Ski resort data scraped with Python, stored in SQLite and reported with Quarto.

## Contents

| File | What it does |
|---|---|
| `scrape.py` | Ski resorts by country (Wikipedia) into `ski.db` |
| `scrape_whistler.py` | Whistler Blackcomb summary data (Wikipedia) |
| `compare_data.py` | Hand-entered comparison of eight Canadian resorts |
| `load_temps.py`, `load_world.py` | Monthly temperatures (World Bank Climate API) and world ski countries |
| `ski_report.qmd` | Main report: charts, Whistler section and world map |
| `whistler_case.qmd` | The case for Whistler Blackcomb |
| `data/resorts.csv` | 25 hand-picked resorts: coordinates, elevation, Wikipedia title, visitor markets |
| `data/peak_periods.csv` | Peak holiday periods per visitor market (2026–27 and 2027 seasons) |
| `load_resorts.py` | Loads the resort list into `ski.db` |
| `fetch_snow.py` | Last week's snowfall, base depth and temperatures (Open-Meteo) |
| `fetch_crowds.py` | Holiday pressure (peak periods, Nager.Date) and Wikipedia interest |
| `score.py` | Snow, crowd and combined scores; weekly ranking with history |
| `weekly.py` | Runs the whole weekly pipeline and renders the home page |
| `weekly_top3.qmd` | This week's top 3 places to ski, and how the score works |

`index.html` is a copy of `weekly_top3.html` (this week's top 3), the website's home page; the country report is `ski_report.html`.

## Run it

Requires Python 3 and [Quarto](https://quarto.org).

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python scrape.py
python scrape_whistler.py
python compare_data.py
python load_temps.py
python load_world.py
quarto render ski_report.qmd
quarto render whistler_case.qmd
```

Tests: `pytest` (offline, no Quarto needed).

## Weekly top 3

Every Monday, run:

```bash
python weekly.py
```

It loads the resorts, fetches snow and crowd signals, scores and ranks every
resort, renders `weekly_top3.qmd` and copies it to `index.html`. It needs
internet access to Open-Meteo, Wikimedia and Nager.Date, and Quarto.
Use `--week YYYY-MM-DD` to redo a past week, or `--no-render` to save data only.
Each run is saved in `ski.db` by week and method version, so past picks stay.

## Caveats

- Temperatures are whole-country averages (1991–2020), not temperatures at resorts.
- Some Wikipedia figures are old or inconsistent; the reports note where.
- Peak holiday periods are hand-entered for the 2026–27 and 2027 seasons and need updating each year.
- Crowds are a proxy (holidays plus Wikipedia interest), not real bookings or prices.

Built with help from Claude Code.
