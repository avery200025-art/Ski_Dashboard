from datetime import date
import pytest
import fetch_crowds, fetch_snow, load_resorts, score
from api_samples import FakeAPI

WEEK = date(2027, 3, 1)


@pytest.fixture(autouse=True)
def no_waiting(monkeypatch):
    """fetch_crowds pauses between Wikimedia calls; tests don't need to wait."""
    monkeypatch.setattr(fetch_crowds.time, "sleep", lambda s: None)  # no peak period for JP, AU, CN or US markets


@pytest.fixture
def pipeline_db(tmp_path, monkeypatch):
    db = tmp_path / "ski.db"
    api = FakeAPI(WEEK, snow={42.86: (10, -8, 2.4), -36.505: (0, 12, 0.1)},
                  views={"Zermatt": (250, 100)}, fail={"Perisher Ski Resort"})
    monkeypatch.setattr("requests.get", api)
    load_resorts.main(db)
    fetch_snow.main(WEEK, db)
    fetch_crowds.main(WEEK, db)
    score.main(WEEK, db)
    return db
