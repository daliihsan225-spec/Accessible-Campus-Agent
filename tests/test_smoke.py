import pytest

from src import config, db, tools


@pytest.fixture(autouse=True)
def demo_db(tmp_path, monkeypatch):
    p = tmp_path / "t.db"
    db.init_db(p, seed=True)
    monkeypatch.setattr(config, "DB_PATH", p)


def test_tc01_tc02_slope():
    assert tools.calculate_slope(30, 360)["status"] == "compliant"
    assert tools.calculate_slope(30, 250)["status"] == "non_compliant"


def test_tc03_missing_measurement_is_not_available():
    assert tools.calculate_slope(None, 360)["status"] == "incomplete"
    r = tools.find_accessible_route("Main Gate", "AI Lab 101")        # الباب بلا قياس
    assert r["accessible"] is False and r["blockers"][0]["status"] == "incomplete"


def test_tc04_route_avoids_steep_ramp_and_step():
    r = tools.find_accessible_route("Main Gate", "Cybersecurity Faculty")
    assert r["accessible"] and r["path"] == ["Main Gate", "AI Engineering Faculty", "Cybersecurity Faculty"]
    assert 3 not in r["segments"]                                     # المنحدر الشديد تُجنّب


def test_route_to_elevator_hall_and_no_path_reports_blockers():
    assert tools.find_accessible_route("Main Gate", "Lab 2F")["accessible"]
    with db.get_conn() as c:
        c.execute("DELETE FROM measurements WHERE segment_id=1")
    r = tools.find_accessible_route("Main Gate", "Third Faculty")
    assert r["accessible"] is False and r["blockers"]


def test_tc05_inches_rejected_with_correction():
    r = tools.check_door_width(32, unit="in")
    assert r["status"] == "rejected" and "سنتيمتر" in r["message"] and "81.3" in r["message"]


def test_door_and_corridor_limits():
    assert tools.check_door_width(82)["status"] == "compliant"
    assert tools.check_door_width(81)["status"] == "non_compliant"
    assert tools.check_corridor_width(90)["status"] == "compliant"
    assert tools.check_corridor_width(None)["status"] == "incomplete"


def test_tc06_only_engineer_approves():
    assert tools.approve_report("auditor")["ok"] is False
    assert tools.approve_report("engineer", "Eng")["ok"] is True


def test_nearest_location_and_building_info():
    assert tools.find_nearest_location(33.3009, 44.4010)["name"] == "AI Engineering Faculty"
    assert "error" in tools.find_nearest_location(200, 0)
    assert tools.get_building_info("Third Faculty")["ok"]
    assert "error" in tools.get_building_info("Nowhere")


def test_report_ranks_fixes_and_is_unapproved():
    rep = tools.generate_report()["report"]
    assert "غير معتمد" in rep and "فحص أولي" in rep
    fixes = rep[rep.index("## الإصلاحات"):]
    assert fixes.index("منحدر شديد") < fixes.index("درج بلا بديل") < fixes.index("باب بلا قياس")


def test_dispatch_handles_bad_calls():
    assert "error" in tools.dispatch("nope", {})
    assert "error" in tools.dispatch("calculate_slope", {"x": 1})
    assert tools.dispatch("calculate_slope", {"rise_cm": 30, "run_cm": 360})["status"] == "compliant"
