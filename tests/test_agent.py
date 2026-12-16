import pytest

from src import agent, config, db


@pytest.fixture(autouse=True)
def demo_db(tmp_path, monkeypatch):
    p = tmp_path / "t.db"
    db.init_db(p, seed=True)
    monkeypatch.setattr(config, "DB_PATH", p)


def fake(script):
    it = iter(script)
    return lambda messages, tools: next(it)


def test_agent_calls_tool_then_answers():
    chat = fake([{"content": "", "tool_calls": [{"name": "find_accessible_route",
                  "arguments": {"start": "Main Gate", "end": "Third Faculty"}}]},
                 {"content": "المسار متاح.", "tool_calls": []}])
    out = agent.run_agent("كيف أصل؟", faculty="x", name="n", stage="1", chat=chat)
    assert out["stopped"] == "answered" and out["steps"][0]["result"]["accessible"] is True


def test_agent_stops_at_max_iterations():
    loop = {"content": "", "tool_calls": [{"name": "calculate_slope", "arguments": {"rise_cm": 1, "run_cm": 10}}]}
    out = agent.run_agent("؟", chat=fake([loop] * 10))
    assert out["stopped"] == "max_iterations" and out["iterations"] == agent.MAX_ITERATIONS


def test_agent_survives_unknown_tool():
    chat = fake([{"content": "", "tool_calls": [{"name": "fly", "arguments": {}}]},
                 {"content": "تعذّر.", "tool_calls": []}])
    out = agent.run_agent("؟", chat=chat)
    assert "error" in out["steps"][0]["result"] and out["answer"] == "تعذّر."
