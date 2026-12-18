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

`index.html` is a copy of `ski_report.html`, used as the website's home page.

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
cp ski_report.html index.html
```

## Caveats

- Temperatures are whole-country averages (1991–2020), not temperatures at resorts.
- Some Wikipedia figures are old or inconsistent; the reports note where.

Built with help from Claude Code.
