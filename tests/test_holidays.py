from datetime import date
import fetch_crowds
import load_resorts
from api_samples import FakeResponse, nager

PEAKS = fetch_crowds.read_peaks()


def test_peaks_valid_and_cover_every_market():
    assert all(p["start"] <= p["end"] for p in PEAKS)
    markets = {m for r in load_resorts.read_resorts() for m in r["markets"]}
    assert markets <= {p["market"] for p in PEAKS}


def test_peak_week_scores_100_with_reason():
    assert fetch_crowds.holiday_pressure(["US", "GB"], PEAKS, {}, date(2026, 12, 28)) == (
        100, "peak: Christmas–New Year (US, GB)")


def test_public_holiday_only_scores_50():
    public = {"JP": [(date(2027, 1, 11), "Coming of Age Day")]}
    assert fetch_crowds.holiday_pressure(["JP"], PEAKS, public, date(2027, 1, 11)) == (
        50, "public holiday: Coming of Age Day (JP)")


def test_quiet_week_scores_0():
    assert fetch_crowds.holiday_pressure(["JP"], PEAKS, {"JP": []}, date(2027, 1, 18)) == (0, "")


def test_week_across_new_year_needs_both_years():
    assert fetch_crowds.holiday_years(date(2026, 12, 28)) == {2026, 2027}
    assert fetch_crowds.holiday_years(date(2027, 3, 1)) == {2027}


def test_parse_nager_keeps_only_national():
    payload = nager("US", [("2027-01-01", "New Year's Day", True), ("2027-03-02", "Texas Independence Day", False)])
    assert fetch_crowds.parse_nager(payload) == [(date(2027, 1, 1), "New Year's Day")]


def test_public_holidays_404_is_empty_and_cached(monkeypatch):
    calls = []
    def fake_get(url, **kw):
        calls.append(url)
        return FakeResponse(None, 404)
    monkeypatch.setattr("requests.get", fake_get)
    cache = {}
    assert fetch_crowds.public_holidays("CN", {2027}, cache) == []
    assert fetch_crowds.public_holidays("CN", {2027}, cache) == []
    assert calls == ["https://date.nager.at/api/v3/PublicHolidays/2027/CN"]
