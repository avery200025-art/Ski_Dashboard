import re
import sqlite3
from pathlib import Path
import matplotlib

QMD = Path(__file__).parent.parent / "weekly_top3.qmd"


def run_cells(workdir, monkeypatch):
    matplotlib.use("Agg")
    monkeypatch.chdir(workdir)
    ns = {"__name__": "__main__"}
    for cell in re.findall(r"```\{python\}\n(.*?)```", QMD.read_text(encoding="utf-8"), re.S):
        exec(cell, ns)
    return ns


def test_cells_run_and_pick_three(pipeline_db, monkeypatch, capsys):
    ns = run_cells(pipeline_db.parent, monkeypatch)
    assert ns["week"] == "2027-03-01"
    assert len(ns["top3"]) == 3 and list(ns["top3"]["rank"]) == [1, 2, 3]
    assert ns["top3"].iloc[0]["resort"] == "Niseko United"
    out = capsys.readouterr().out
    assert "Niseko United" in out and "no data" in out and "closed" in out


def test_links_country_report():
    assert "](ski_report.html)" in QMD.read_text(encoding="utf-8")


def test_cells_run_when_nothing_qualifies(pipeline_db, monkeypatch, capsys):
    with sqlite3.connect(pipeline_db) as con:
        con.execute("UPDATE weekly_scores SET closed = 1, rank = NULL")
    ns = run_cells(pipeline_db.parent, monkeypatch)
    assert ns["top3"].empty
    assert "No resort qualifies this week." in capsys.readouterr().out
