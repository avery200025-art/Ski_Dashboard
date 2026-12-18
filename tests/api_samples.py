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


from urllib.parse import unquote


def pageviews(title: str, start: date, daily_views: list[int]) -> dict:
    """GET /metrics/pageviews/per-article/.../daily/{start}/{end}."""
    return {"items": [{"project": "en.wikipedia", "article": title.replace(" ", "_"),
                       "granularity": "daily", "timestamp": (start + timedelta(days=i)).strftime("%Y%m%d00"),
                       "access": "all-access", "agent": "user", "views": v}
                      for i, v in enumerate(daily_views)]}


class FakeAPI:
    """Stands in for requests.get, routing by host. By default every resort has an
    open, ordinary week: 5 cm/day, -6 °C highs, 1.5 m base, 100 views/day now and a year ago,
    no public holidays."""

    def __init__(self, ws, snow=None, views=None, holidays=None, fail=()):
        self.ws = ws
        self.snow = snow or {}          # latitude -> (cm per day, tmax °C, depth m)
        self.views = views or {}        # wiki title -> (views/day this week, views/day a year ago)
        self.holidays = holidays or {}  # "US" -> [("2027-01-01", "New Year's Day")]
        self.fail = set(fail)           # latitudes, wiki titles or country codes that fail
        self.calls = []

    def __call__(self, url, params=None, headers=None, timeout=None):
        self.calls.append((url, params, headers))
        if "open-meteo" in url:
            if params["latitude"] in self.fail:
                raise requests.ConnectionError("down")
            cm, tmax, depth = self.snow.get(params["latitude"], (5, -6, 1.5))
            return FakeResponse(open_meteo(self.ws + timedelta(days=1), [cm] * 15, [tmax] * 15, [depth] * 15))
        if "wikimedia" in url:
            parts = url.split("/")
            title = unquote(parts[-4]).replace("_", " ")
            if title in self.fail:
                return FakeResponse({"title": "Not found."}, 404)
            start, end = (date(int(s[:4]), int(s[4:6]), int(s[6:8])) for s in parts[-2:])
            now, before = self.views.get(title, (100, 100))
            rate = before if end < self.ws - timedelta(days=300) else now
            return FakeResponse(pageviews(title, start, [rate] * ((end - start).days + 1)))
        if "nager" in url:
            year, code = url.split("/")[-2:]
            if code in self.fail:
                return FakeResponse(None, 404)
            rows = [(d, n, True) for d, n in self.holidays.get(code, []) if d.startswith(year)]
            return FakeResponse(nager(code, rows))
        raise AssertionError(f"unexpected URL {url}")
