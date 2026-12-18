from datetime import date
import pytest
import weeks
import score


@pytest.mark.parametrize("d", [date(2026, 12, 28), date(2026, 12, 30), date(2027, 1, 3)])
def test_week_start_is_latest_monday(d):
    assert weeks.week_start(d) == date(2026, 12, 28)


def test_windows():
    ws = date(2026, 12, 28)
    assert weeks.snow_window(ws) == (date(2026, 12, 21), date(2026, 12, 27))
    assert weeks.holiday_window(ws) == (date(2026, 12, 28), date(2027, 1, 3))
    start, end = weeks.baseline_window(ws)
    assert (start, end) == (date(2025, 12, 8), date(2026, 1, 11))
    assert (end - start).days + 1 == 35


def test_snow_parts_and_caps():
    assert score.fresh_score(25) == 50 and score.fresh_score(80) == 100
    assert score.base_score(75) == 50 and score.base_score(400) == 100
    assert score.cold_score(-2) == 100 and score.cold_score(-10) == 100
    assert score.cold_score(5) == 0 and score.cold_score(12) == 0
    assert score.cold_score(1.5) == 50


def test_snow_score():
    assert score.snow_score(25, 75, 1.5) == 50.0
    assert score.snow_score(48, 160, -5) == 98.0
    assert score.snow_score(None, 160, -5) is None


def test_interest_and_crowd():
    assert score.interest_score(700, 700) == 50.0
    assert score.interest_score(1400, 700) == 100.0
    assert score.interest_score(5000, 700) == 100.0
    assert score.interest_score(100, 0) is None
    assert score.interest_score(None, 700) is None
    assert score.crowd_score(100, 50) == 80.0
    assert score.crowd_score(0, None) is None


def test_combined():
    assert score.combined_score(98, 80) == 66.8
    assert score.combined_score(50, 50, 0.5, 0.5) == 50.0
