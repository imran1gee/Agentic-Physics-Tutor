import math

from agent import PROBLEM, Trace, run_scripted
from tools import run_tool


def test_solve_returns_two_roots():
    out = run_tool("solve_for", {"equation": "y0 + v0*sin(theta)*t - g*t**2/2 = 0", "variable": "t"})
    assert len(out["solutions"]) == 2


def test_evaluate_numeric():
    out = run_tool("evaluate", {"expression": "a*b + 1", "values": {"a": 2, "b": 3}})
    assert out["value"] == 7.0


def test_evaluate_missing_value_is_reported_not_raised():
    out = run_tool("evaluate", {"expression": "a*b", "values": {"a": 2}})
    assert "error" in out


def test_verify_accepts_correct_answer():
    out = run_tool("verify", {"equation": "x - 2*y = 0", "values": {"x": 4, "y": 2}})
    assert out["ok"] is True


def test_verify_rejects_wrong_answer():
    out = run_tool("verify", {"equation": "x - 2*y = 0", "values": {"x": 5, "y": 2}})
    assert out["ok"] is False


def test_unknown_tool_is_an_error_result():
    assert "error" in run_tool("no_such_tool", {})


def test_scripted_agent_matches_analytic_range():
    trace = Trace()
    result = run_scripted(PROBLEM, trace)
    expected = PROBLEM["givens"]["v0"] ** 2 * math.sin(2 * PROBLEM["givens"]["theta"]) / PROBLEM["givens"]["g"]
    assert result is not None and result["verified"]
    assert abs(result["answer"] - expected) < 1e-6
    # solve, evaluate both roots, range, verify
    assert len(trace.steps) == 5
