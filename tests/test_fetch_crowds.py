import sqlite3
from datetime import date
import fetch_crowds
import load_resorts
from api_samples import FakeAPI

WS = date(2026, 12, 28)


def test_views_url_headers_and_sum(monkeypatch):
    api = FakeAPI(WS, views={"Val-d'Isère": (300, 100)})
    monkeypatch.setattr("requests.get", api)
    assert fetch_crowds.views("Val-d'Isère", date(2026, 12, 21), date(2026, 12, 27)) == 2100
    url, _, headers = api.calls[0]
    assert url.endswith("/user/Val-d%27Is%C3%A8re/daily/20261221/20261227")
    assert headers["User-Agent"].startswith("ski-areas-quarto-demo")


def test_views_404_is_none(monkeypatch):
    monkeypatch.setattr("requests.get", FakeAPI(WS, fail={"Niseko"}))
    assert fetch_crowds.views("Niseko", date(2026, 12, 21), date(2026, 12, 27)) is None


def test_main_writes_crowd_rows(tmp_path, monkeypatch):
    db = tmp_path / "ski.db"
    load_resorts.main(db)
    api = FakeAPI(WS, views={"Niseko": (200, 100)}, fail={"Thredbo"})
    monkeypatch.setattr("requests.get", api)
    assert fetch_crowds.main(WS, db) == 24
    fetch_crowds.main(WS, db)  # re-run replaces
    with sqlite3.connect(db) as con:
        con.row_factory = sqlite3.Row
        rows = {r["resort"]: r for r in con.execute("SELECT * FROM weekly_crowd")}
    assert len(rows) == 25
    niseko = rows["Niseko United"]
    assert niseko["views_7d"] == 1400 and niseko["views_baseline"] == 700
    assert niseko["interest_score"] == 100 and niseko["holiday_score"] == 100
    assert niseko["holiday_reason"].startswith("peak: Summer school holidays (AU)")
    assert niseko["crowd_score"] == 100
    assert rows["Thredbo"]["crowd_score"] is None and rows["Thredbo"]["holiday_score"] == 100
    assert any("PublicHolidays/2026/" in c[0] for c in api.calls)
    assert any("PublicHolidays/2027/" in c[0] for c in api.calls)


def test_views_short_window_is_none(monkeypatch):
    from api_samples import FakeResponse, pageviews
    six_days = pageviews("Niseko", date(2026, 12, 21), [100] * 6)
    monkeypatch.setattr("requests.get", lambda url, **kw: FakeResponse(six_days))
    assert fetch_crowds.views("Niseko", date(2026, 12, 21), date(2026, 12, 27)) is None


def test_failed_rerun_keeps_saved_crowd(tmp_path, monkeypatch):
    db = tmp_path / "ski.db"
    load_resorts.main(db)
    monkeypatch.setattr("requests.get", FakeAPI(WS))
    fetch_crowds.main(WS, db)
    monkeypatch.setattr("requests.get", FakeAPI(WS, fail={"Niseko"}))
    fetch_crowds.main(WS, db)
    with sqlite3.connect(db) as con:
        kept = con.execute("SELECT crowd_score FROM weekly_crowd WHERE resort='Niseko United'").fetchone()[0]
    assert kept is not None


def test_views_retries_after_rate_limit(monkeypatch):
    from api_samples import FakeResponse, pageviews
    replies = [FakeResponse({"title": "Too many requests"}, 429),
               FakeResponse(pageviews("Niseko", date(2026, 12, 21), [100] * 7))]
    monkeypatch.setattr("requests.get", lambda url, **kw: replies.pop(0))
    monkeypatch.setattr(fetch_crowds.time, "sleep", lambda s: None)
    assert fetch_crowds.views("Niseko", date(2026, 12, 21), date(2026, 12, 27)) == 700
