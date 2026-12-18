import sqlite3
from datetime import date
import requests
import fetch_snow
import load_resorts
from api_samples import FakeResponse, open_meteo

WS = date(2026, 12, 14)  # window Dec 7-13
# 15 days Dec 1..15: 6 days before the window, 7 window days, 2 after
SNOW = [99] * 6 + [10, 0, 5, 20, 0, 8, 5] + [99] * 2
TMAX = [10] * 6 + [-5] * 7 + [10] * 2
DEPTH = [0.5] * 12 + [1.6] + [0.5] * 2
SAMPLE = open_meteo(date(2026, 12, 15), SNOW, TMAX, DEPTH)


def test_parse_uses_only_the_window():
    assert fetch_snow.parse(SAMPLE, WS) == {"fresh_cm": 48, "depth_cm": 160, "mean_high_c": -5}


def test_parse_missing_day_gives_none():
    gap = open_meteo(date(2026, 12, 15), SNOW[:9] + [None] + SNOW[10:], TMAX, DEPTH)
    assert fetch_snow.parse(gap, WS)["fresh_cm"] is None


def test_fetch_sends_elevation_and_window(monkeypatch):
    seen = {}
    def fake_get(url, params=None, **kw):
        seen.update(params, url=url)
        return FakeResponse(SAMPLE)
    monkeypatch.setattr("requests.get", fake_get)
    resort = {"lat": 42.86, "lon": 140.70, "elevation_m": 1000, "resort": "Niseko United"}
    fetch_snow.fetch(resort, WS)
    assert seen["url"] == fetch_snow.URL
    assert (seen["latitude"], seen["longitude"], seen["elevation"]) == (42.86, 140.70, 1000)
    assert (seen["start_date"], seen["end_date"]) == ("2026-12-07", "2026-12-13")
    assert "past_days" not in seen and "snow_depth" in seen["hourly"]


def test_old_week_uses_historical_api(monkeypatch):
    seen = {}
    def fake_get(url, params=None, **kw):
        seen.update(params, url=url)
        return FakeResponse(SAMPLE)
    monkeypatch.setattr("requests.get", fake_get)
    monkeypatch.setattr(fetch_snow, "today", lambda: date(2027, 6, 1))
    fetch_snow.fetch({"lat": 1, "lon": 2, "elevation_m": 3, "resort": "X"}, WS)
    assert seen["url"] == fetch_snow.HISTORICAL_URL


def test_failed_rerun_keeps_saved_data(tmp_path, monkeypatch):
    db = tmp_path / "ski.db"
    load_resorts.main(db)
    monkeypatch.setattr("requests.get", lambda url, params=None, **kw: FakeResponse(SAMPLE))
    fetch_snow.main(WS, db)
    def down(url, params=None, **kw):
        raise requests.ConnectionError("down")
    monkeypatch.setattr("requests.get", down)
    assert fetch_snow.main(WS, db) == 0
    with sqlite3.connect(db) as con:
        kept = con.execute("SELECT snow_score FROM weekly_snow WHERE resort='Niseko United'").fetchone()[0]
    assert kept == 98.0


def test_main_one_failure_does_not_stop_run(tmp_path, monkeypatch):
    db = tmp_path / "ski.db"
    load_resorts.main(db)
    def fake_get(url, params=None, **kw):
        if params["latitude"] == -36.505:  # Thredbo
            raise requests.ConnectionError("down")
        return FakeResponse(SAMPLE)
    monkeypatch.setattr("requests.get", fake_get)
    fetch_snow.main(WS, db)
    assert fetch_snow.main(WS, db) == 24
    with sqlite3.connect(db) as con:
        rows = dict(con.execute("SELECT resort, snow_score FROM weekly_snow WHERE week_start='2026-12-14'"))
    assert len(rows) == 25
    assert rows["Thredbo"] is None and rows["Niseko United"] == 98.0
