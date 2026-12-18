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
"""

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
