import sqlite3
from datetime import date
import pandas as pd
import fetch_crowds, fetch_snow, load_resorts, score
from api_samples import FakeAPI

def frame(rows):
    return pd.DataFrame(rows, columns=["resort", "snow_score", "crowd_score", "depth_cm"])


def test_closed_and_no_data_never_ranked():
    df = score.rank_week(frame([("Bare", 100, 0, 20), ("Gap", None, 10, 200),
                                ("A", 80, 20, 150), ("B", 60, 20, 150)]))
    r = df.set_index("resort")
    assert bool(r.loc["Bare", "closed"]) and pd.isna(r.loc["Bare", "rank"])
    assert bool(r.loc["Gap", "no_data"]) and pd.isna(r.loc["Gap", "combined"])
    assert r.loc["A", "rank"] == 1 and r.loc["B", "rank"] == 2   # only 2 eligible: no crash


def test_tie_broken_by_snow():
    # combined: X = 0.6*70+0.4*80 = 74, Y = 0.6*60+0.4*95 = 74
    r = score.rank_week(frame([("Y", 60, 5, 150), ("X", 70, 20, 150)])).set_index("resort")
    assert r.loc["X", "rank"] == 1 and r.loc["Y", "rank"] == 2


def test_why():
    row = {"no_data": False, "fresh_cm": 48, "depth_cm": 160, "holiday_score": 0, "holiday_reason": ""}
    assert score.why(row) == "48 cm fresh, 160 cm base, no holidays in its markets"
    row |= {"holiday_score": 100, "holiday_reason": "peak: Carnival (BR)"}
    assert score.why(row) == "48 cm fresh, 160 cm base, peak: Carnival (BR)"


def test_robustness_and_stable():
    df = score.rank_week(frame([("A", 95, 10, 200), ("B", 70, 30, 200), ("C", 60, 20, 200),
                                ("D", 40, 0, 200), ("E", 20, 90, 200)]))
    res = score.robustness(df)
    assert set(res) == {"0.6 / 0.4 (used)", "0.5 / 0.5", "0.7 / 0.3", "rank average"}
    assert all(len(v) == 3 for v in res.values())
    assert score.stable(res)[0] == "A"


def test_main_history(tmp_path, monkeypatch):
    db, ws = tmp_path / "ski.db", date(2027, 1, 18)
    load_resorts.main(db)
    monkeypatch.setattr("requests.get", FakeAPI(ws, snow={-36.505: (0, 10, 0.1)}, fail={"Zermatt"}))
    fetch_snow.main(ws, db); fetch_crowds.main(ws, db)
    score.main(ws, db); score.main(ws, db)
    score.main(ws, db, version="v2", w_snow=0.7, w_crowd=0.3)
    with sqlite3.connect(db) as con:
        counts = dict(con.execute("SELECT method_version, COUNT(*) FROM weekly_scores GROUP BY 1"))
        thredbo = con.execute("SELECT closed, rank FROM weekly_scores WHERE resort='Thredbo' AND method_version='v1'").fetchone()
        zermatt = con.execute("SELECT no_data, rank FROM weekly_scores WHERE resort='Zermatt' AND method_version='v1'").fetchone()
        top = con.execute("SELECT COUNT(*) FROM weekly_scores WHERE method_version='v1' AND rank <= 3").fetchone()[0]
    assert counts == {"v1": 25, "v2": 25}
    assert thredbo == (1, None) and zermatt == (1, None) and top == 3
