from src import db, tools


def test_tc01_slope_83_is_compliant():
    assert tools.check_slope(30, 360)["status"] == "compliant"


def test_tc02_slope_12_is_non_compliant():
    assert tools.check_slope(30, 250)["status"] == "non_compliant"


def test_missing_measurement_is_incomplete_not_available():
    assert tools.check_slope(None, 360)["status"] == "incomplete"
    assert tools.check_slope(30, 0)["status"] == "incomplete"


def test_db_has_five_tables_and_standards(tmp_path):
    p = db.init_db(tmp_path / "t.db")
    with db.get_conn(p) as c:
        names = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert {"points", "segments", "measurements", "standards", "fixes"} <= names
        assert c.execute("SELECT COUNT(*) FROM standards").fetchone()[0] == 5
