"""Date windows for a weekly run.

A run is labelled by week_start, the most recent Monday (today if Monday).
The pick looks ahead to week_start..week_start+6 (holidays); snow and
pageviews describe the 7 days before it. The pageview baseline is the
5 weeks centred on that window one year earlier (364 days keeps weekdays aligned).
"""
from datetime import date, timedelta


def week_start(d: date) -> date:
    return d - timedelta(days=d.weekday())


def snow_window(ws: date) -> tuple[date, date]:
    return ws - timedelta(days=7), ws - timedelta(days=1)


def holiday_window(ws: date) -> tuple[date, date]:
    return ws, ws + timedelta(days=6)


def baseline_window(ws: date) -> tuple[date, date]:
    return ws - timedelta(days=7 + 364 + 14), ws - timedelta(days=1 + 364 - 14)
