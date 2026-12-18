import sqlite3
from datetime import date
import weekly
from api_samples import FakeAPI


def test_runs_stages_renders_and_copies(tmp_path, monkeypatch):
    db, calls = tmp_path / "ski.db", []
    monkeypatch.setattr("requests.get", FakeAPI(date(2027, 2, 15)))
    monkeypatch.setattr(weekly.shutil, "which", lambda name: "/usr/bin/quarto")
    monkeypatch.setattr(weekly.subprocess, "run", lambda cmd, **kw: calls.append(("run", cmd, kw["cwd"])))
    monkeypatch.setattr(weekly.shutil, "copyfile", lambda a, b: calls.append(("copy", a.name, b.name)))
    assert weekly.main(["--week", "2027-02-17"], db) == 0
    assert calls == [("run", ["quarto", "render", "weekly_top3.qmd"], weekly.ROOT),
                     ("copy", "weekly_top3.html", "index.html")]
    with sqlite3.connect(db) as con:
        weeks_saved = {r[0] for r in con.execute("SELECT DISTINCT week_start FROM weekly_scores")}
    assert weeks_saved == {"2027-02-15"}


def test_no_render_and_missing_quarto(tmp_path, monkeypatch):
    monkeypatch.setattr("requests.get", FakeAPI(date(2027, 2, 15)))
    monkeypatch.setattr(weekly.subprocess, "run", lambda *a, **k: (_ for _ in ()).throw(AssertionError))
    assert weekly.main(["--week", "2027-02-15", "--no-render"], tmp_path / "a.db") == 0
    monkeypatch.setattr(weekly.shutil, "which", lambda name: None)
    assert weekly.main(["--week", "2027-02-15"], tmp_path / "b.db") == 1
