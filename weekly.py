"""Run the weekly top 3 pipeline end to end, then render the home page.

Stages: load_resorts -> fetch_snow -> fetch_crowds -> score, then
`quarto render weekly_top3.qmd` and copy weekly_top3.html to index.html.
Run it on Monday:  python weekly.py   (or --week YYYY-MM-DD to redo a past week).
Needs internet access to Open-Meteo, Wikimedia and Nager.Date, and Quarto.
"""
import argparse
import shutil
import subprocess
from datetime import date
from pathlib import Path

import fetch_crowds
import fetch_snow
import load_resorts
import score
from weeks import week_start

ROOT = Path(__file__).parent
DB_PATH = ROOT / "ski.db"


def main(argv: list[str] | None = None, db: Path = DB_PATH) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--week", type=date.fromisoformat, default=date.today(),
                        help="any date in the week to score (default: today)")
    parser.add_argument("--no-render", action="store_true", help="save data only")
    args = parser.parse_args(argv)
    ws = week_start(args.week)

    load_resorts.main(db)
    fetch_snow.main(ws, db)
    fetch_crowds.main(ws, db)
    score.main(ws, db)

    if args.no_render:
        return 0
    if shutil.which("quarto") is None:
        print("Quarto not found. Data is saved; render by hand with:\n"
              "  quarto render weekly_top3.qmd && cp weekly_top3.html index.html")
        return 1
    subprocess.run(["quarto", "render", "weekly_top3.qmd"], check=True, cwd=ROOT)
    shutil.copyfile(ROOT / "weekly_top3.html", ROOT / "index.html")
    print("Rendered weekly_top3.html and copied it to index.html")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
