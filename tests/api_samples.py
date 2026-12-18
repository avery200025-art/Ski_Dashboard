"""Hand-built responses in each API's documented shape, plus a fake requests.get."""
from datetime import date, timedelta
import requests


class FakeResponse:
    def __init__(self, payload, status=200):
        self.payload, self.status_code = payload, status

    def json(self):
        return self.payload

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"{self.status_code} error")


def open_meteo(end: date, snowfall_cm, tmax_c, depth_m) -> dict:
    """GET /v1/forecast, daily=snowfall_sum,temperature_2m_max, hourly=snow_depth.
    One value per day ending `end`; each depth is repeated for the day's 24 hours."""
    days = [end - timedelta(days=len(snowfall_cm) - 1 - i) for i in range(len(snowfall_cm))]
    return {
        "latitude": 42.86, "longitude": 140.7, "elevation": 1000.0, "timezone": "Asia/Tokyo",
        "daily_units": {"time": "iso8601", "snowfall_sum": "cm", "temperature_2m_max": "°C"},
        "daily": {"time": [d.isoformat() for d in days],
                  "snowfall_sum": list(snowfall_cm), "temperature_2m_max": list(tmax_c)},
        "hourly_units": {"time": "iso8601", "snow_depth": "m"},
        "hourly": {"time": [f"{d.isoformat()}T{h:02d}:00" for d in days for h in range(24)],
                   "snow_depth": [v for v in depth_m for _ in range(24)]},
    }


def nager(code: str, holidays: list[tuple[str, str, bool]]) -> list[dict]:
    """GET /api/v3/PublicHolidays/{year}/{code}: (iso date, English name, global)."""
    return [{"date": d, "localName": n, "name": n, "countryCode": code, "fixed": False,
             "global": g, "counties": None if g else [f"{code}-XX"], "launchYear": None,
             "types": ["Public"]} for d, n, g in holidays]
