import sqlite3
import load_resorts


def test_about_25_resorts_both_hemispheres_unique_names():
    rows = load_resorts.read_resorts()
    assert 20 <= len(rows) <= 30
    assert any(r["lat"] < 0 for r in rows) and any(r["lat"] > 0 for r in rows)
    assert len({r["resort"] for r in rows}) == len(rows)


def test_markets_include_own_country():
    for r in load_resorts.read_resorts():
        assert load_resorts.COUNTRY_CODES[r["country"]] in r["markets"], r["resort"]


def test_types_and_ranges():
    for r in load_resorts.read_resorts():
        assert -90 <= r["lat"] <= 90 and -180 <= r["lon"] <= 180
        assert isinstance(r["elevation_m"], int) and 300 <= r["elevation_m"] <= 4000
        assert r["wiki_title"]
        assert all(len(m) == 2 and m.isupper() for m in r["markets"])


def test_main_replaces_table(tmp_path):
    db = tmp_path / "ski.db"
    load_resorts.main(db)
    assert load_resorts.main(db) == len(load_resorts.read_resorts())
    with sqlite3.connect(db) as con:
        n = con.execute("SELECT COUNT(*) FROM resorts").fetchone()[0]
        m = con.execute("SELECT markets FROM resorts WHERE resort='Niseko United'").fetchone()[0]
    assert n == len(load_resorts.read_resorts())
    assert m == "JP;AU;CN"
