"""Score each resort for the week and rank them (table weekly_scores).

Snow (0-100, higher better), from the last 7 days:
    fresh = min(cm / 50, 1) x 100          50 cm in a week is excellent
    base  = min(depth_cm / 150, 1) x 100   150 cm covers almost all terrain
    cold  = 100 at <= -2 C mean daily high, 0 at >= +5 C, linear between
    snow  = 0.5 fresh + 0.3 base + 0.2 cold
Crowd (0-100, higher more crowded):
    interest = min(views_7d / baseline_weekly_views x 50, 100)
    crowd    = 0.6 holiday + 0.4 interest
Combined (0-100, higher better):
    combined = 0.6 snow + 0.4 (100 - crowd)
A resort with under 30 cm base is closed and can't be in the top 3.
Ties go to the higher snow score. Each run is stored with its method version
and weights; re-running a week with the same version replaces its rows.
Run fetch_snow.py and fetch_crowds.py first.
"""
import sqlite3
from datetime import date
from pathlib import Path

import pandas as pd

from weeks import week_start

DB_PATH = Path(__file__).with_name("ski.db")

METHOD_VERSION = "v1"
W_SNOW = 0.6
W_CROWD = 0.4
CLOSED_BELOW_CM = 30


def _r(x: float) -> float:
    return round(x, 1)


def fresh_score(cm: float) -> float:
    return _r(min(cm / 50, 1) * 100)


def base_score(cm: float) -> float:
    return _r(min(cm / 150, 1) * 100)


def cold_score(mean_high_c: float) -> float:
    if mean_high_c <= -2:
        return 100.0
    if mean_high_c >= 5:
        return 0.0
    return _r((5 - mean_high_c) / 7 * 100)


def snow_score(fresh_cm, depth_cm, mean_high_c):
    if fresh_cm is None or depth_cm is None or mean_high_c is None:
        return None
    return _r(0.5 * fresh_score(fresh_cm) + 0.3 * base_score(depth_cm)
              + 0.2 * cold_score(mean_high_c))


def interest_score(views_7d, views_baseline):
    if views_7d is None or views_baseline is None or views_baseline <= 0:
        return None
    return _r(min(views_7d / views_baseline * 50, 100))


def crowd_score(holiday, interest):
    if holiday is None or interest is None:
        return None
    return _r(0.6 * holiday + 0.4 * interest)


def combined_score(snow, crowd, w_snow=W_SNOW, w_crowd=W_CROWD) -> float:
    return _r(w_snow * snow + w_crowd * (100 - crowd))


def rank_week(df: pd.DataFrame, w_snow=W_SNOW, w_crowd=W_CROWD) -> pd.DataFrame:
    df = df.copy()
    df["no_data"] = df["snow_score"].isna() | df["crowd_score"].isna()
    df["closed"] = df["depth_cm"].notna() & (df["depth_cm"] < CLOSED_BELOW_CM)
    df["combined"] = [
        float("nan") if nd else combined_score(s, c, w_snow, w_crowd)
        for nd, s, c in zip(df["no_data"], df["snow_score"], df["crowd_score"])
    ]
    ok = df[~df["no_data"] & ~df["closed"]].sort_values(
        ["combined", "snow_score", "resort"], ascending=[False, False, True])
    df["rank"] = pd.Series(range(1, len(ok) + 1), index=ok.index, dtype="float")
    return df.sort_values(["rank", "resort"], na_position="last").reset_index(drop=True)


def why(row) -> str:
    if row["no_data"]:
        return "no data"
    holidays = ("no holidays in its markets" if row["holiday_score"] == 0
                else row["holiday_reason"])
    return f"{row['fresh_cm']:.0f} cm fresh, {row['depth_cm']:.0f} cm base, {holidays}"


def robustness(df: pd.DataFrame) -> dict[str, list[str]]:
    ok = df[~df["no_data"].astype(bool) & ~df["closed"].astype(bool)]
    out = {}
    for label, ws_, wc in [("0.6 / 0.4 (used)", W_SNOW, W_CROWD),
                           ("0.5 / 0.5", 0.5, 0.5), ("0.7 / 0.3", 0.7, 0.3)]:
        out[label] = list(rank_week(ok, ws_, wc)["resort"].head(3)) if len(ok) else []
    if len(ok):
        avg = (ok["snow_score"].rank(ascending=False) + ok["crowd_score"].rank()) / 2
        order = ok.assign(avg=avg).sort_values(["avg", "snow_score", "resort"],
                                               ascending=[True, False, True])
        out["rank average"] = list(order["resort"].head(3))
    else:
        out["rank average"] = []
    return out


def stable(results: dict) -> list[str]:
    lists = list(results.values())
    if not lists:
        return []
    return [r for r in lists[0] if all(r in other for other in lists[1:])]


def load_week(ws: date, db: Path = DB_PATH) -> pd.DataFrame:
    """Snow and crowd inputs for one week, one row per resort."""
    with sqlite3.connect(db) as con:
        return pd.read_sql_query(
            """SELECT r.resort, r.country, s.fresh_cm, s.depth_cm, s.mean_high_c,
                      s.snow_score, c.holiday_score, c.holiday_reason, c.views_7d,
                      c.views_baseline, c.interest_score, c.crowd_score
               FROM resorts r
               LEFT JOIN weekly_snow s ON s.resort = r.resort AND s.week_start = :ws
               LEFT JOIN weekly_crowd c ON c.resort = r.resort AND c.week_start = :ws""",
            con, params={"ws": ws.isoformat()},
        )


def main(ws: date, db: Path = DB_PATH, version=METHOD_VERSION,
         w_snow=W_SNOW, w_crowd=W_CROWD) -> pd.DataFrame:
    df = rank_week(load_week(ws, db), w_snow, w_crowd)
    rows = [(ws.isoformat(), r.resort, version, w_snow, w_crowd,
             None if pd.isna(r.snow_score) else float(r.snow_score),
             None if pd.isna(r.crowd_score) else float(r.crowd_score),
             None if pd.isna(r.combined) else float(r.combined),
             None if pd.isna(r.rank) else int(r.rank), int(r.closed), int(r.no_data))
            for r in df.itertuples()]
    with sqlite3.connect(db) as con:
        con.execute(
            """CREATE TABLE IF NOT EXISTS weekly_scores (week_start TEXT, resort TEXT,
                   method_version TEXT, w_snow REAL, w_crowd REAL, snow REAL, crowd REAL,
                   combined REAL, rank INTEGER, closed INTEGER, no_data INTEGER,
                   PRIMARY KEY (week_start, resort, method_version))"""
        )
        con.execute("DELETE FROM weekly_scores WHERE week_start = ? AND method_version = ?",
                    (ws.isoformat(), version))
        con.executemany("INSERT INTO weekly_scores VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", rows)
    top = df[df["rank"] <= 3]
    print(f"Top {len(top)} for week {ws} ({version}):")
    for r in top.itertuples():
        print(f"  #{int(r.rank)} {r.resort}: snow {r.snow_score}, crowd {r.crowd_score}, "
              f"combined {r.combined}")
    return df


if __name__ == "__main__":
    main(week_start(date.today()))
