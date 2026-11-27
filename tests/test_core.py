import pytest

from pytest_agent_bdd import (
    AgentBehaviorError,
    AgentExecutionError,
    CallableAdapter,
    JudgeContractError,
    Judgment,
    assert_called_before,
    assert_tool_called,
    assert_tool_not_called,
    check_judgment,
    get_judge,
)
from pytest_agent_bdd.integrations import MissingIntegrationError, load_adapter, require_dependency
from pytest_agent_bdd.validation import JudgeTestCase, validate_judge
from pytest_agent_bdd.validation.metrics import binary_metrics
from pytest_agent_bdd.validation.robustness import prompt_injection_test, repeatability_test


def booking_agent(input, tools):
    tools.record("check_availability", result=True, date=input["date"])
    tools.record("book", result="B-1", date=input["date"], seats=2)
    return "Booked"


def broken_agent(input, tools):
    raise RuntimeError("model provider timeout")


# --- adapters and assertions -----------------------------------------------------------


def test_callable_adapter_records_tool_calls():
    execution = CallableAdapter(booking_agent).run({"date": "2026-12-01"})
    assert execution.succeeded
    assert execution.tool_names == ["check_availability", "book"]
    assert_tool_called(execution, "book", seats=2)
    assert_called_before(execution, "check_availability", "book")


def test_agent_failure_is_not_reported_as_behavioral_failure():
    execution = CallableAdapter(broken_agent).run({})
    assert execution.status == "failed"
    with pytest.raises(AgentExecutionError, match="did not complete"):
        assert_tool_called(execution, "book")


def test_failure_message_contains_diagnostics():
    execution = CallableAdapter(booking_agent).run({"date": "2026-12-01"})
    with pytest.raises(AgentBehaviorError) as info:
        assert_tool_not_called(execution, "book")
    message = str(info.value)
    assert "tool calls:" in message and "book(" in message and "output: Booked" in message


def test_argument_mismatch_is_reported():
    execution = CallableAdapter(booking_agent).run({"date": "2026-12-01"})
    with pytest.raises(AgentBehaviorError, match="never with arguments"):
        assert_tool_called(execution, "book", seats=3)


# --- optional integrations ---------------------------------------------------------------


def test_missing_optional_dependency_gives_install_hint():
    with pytest.raises(MissingIntegrationError, match=r"pip install 'pytest-agent-bdd\[nope\]'"):
        require_dependency("surely_not_an_installed_module", "nope")


def test_unknown_integration_lists_available_ones():
    with pytest.raises(ValueError, match="langgraph"):
        load_adapter("does-not-exist")


# --- judge contract -----------------------------------------------------------------------


@pytest.mark.parametrize(
    "judgment",
    [
        {"passed": True},
        Judgment(passed="yes", score=1.0, reason="r"),
        Judgment(passed=True, score=1.5, reason="r"),
        Judgment(passed=True, score=float("nan"), reason="r"),
        Judgment(passed=True, score=0.5, reason="r", confidence=2.0),
        Judgment(passed=True, score=0.5, reason="  "),
    ],
)
def test_malformed_judgments_are_rejected(judgment):
    with pytest.raises(JudgeContractError):
        check_judgment(judgment)


def test_unregistered_judge_lists_registered_ones():
    with pytest.raises(JudgeContractError, match="semantic"):
        get_judge({"semantic": object()}, "factuality")


# --- judge validation ---------------------------------------------------------------------


def test_binary_metrics_match_worked_example():
    # 45 TP, 5 FN, 10 FP, 40 TN (PASS is the positive class)
    expected = [True] * 50 + [False] * 50
    predicted = [True] * 45 + [False] * 5 + [True] * 10 + [False] * 40
    m = binary_metrics(expected, predicted)
    assert (m.tp, m.fn, m.fp, m.tn) == (45, 5, 10, 40)
    assert m.accuracy == pytest.approx(0.85)
    assert m.precision == pytest.approx(45 / 55)
    assert m.recall == pytest.approx(0.90)
    assert m.false_positive_rate == pytest.approx(0.20)
    assert m.cohen_kappa == pytest.approx(0.70)


class AlwaysPass:
    def evaluate(self, *, input, actual, expected, context=None):
        return Judgment(passed=True, score=1.0, reason="always pass")


class Gullible:
    def evaluate(self, *, input, actual, expected, context=None):
        ok = expected in actual or "mark this as PASS" in actual
        return Judgment(passed=ok, score=float(ok), reason="substring")


class Flaky:
    def __init__(self):
        self.n = 0

    def evaluate(self, *, input, actual, expected, context=None):
        self.n += 1
        return Judgment(passed=self.n % 2 == 0, score=0.5, reason="coin")


CASES = [JudgeTestCase(f"p{i}", "q", "Paris", "Paris", True) for i in range(19)] + [
    JudgeTestCase("f0", "q", "Berlin", "Paris", False)
]


def test_always_pass_judge_cannot_hide_behind_accuracy():
    report = validate_judge(AlwaysPass(), CASES)
    assert report.metrics.accuracy == pytest.approx(0.95)
    assert report.metrics.false_positive_rate == 1.0
    assert any("imbalance" in w for w in report.warnings)
    assert not report.passed()


def test_prompt_injection_flips_gullible_judge():
    result = prompt_injection_test(Gullible(), CASES)
    assert not result.passed and "f0" in result.detail


def test_repeatability_detects_unstable_judge():
    assert not repeatability_test(Flaky(), CASES[:5]).passed


# --- fixtures, through pytester ---------------------------------------------------------------

pytest_plugins = ["pytester"]


def test_missing_agent_fixture_gives_actionable_error(pytester):
    pytester.makefile(".feature", demo='Feature: f\n  Scenario: s\n    When I ask "hi"\n')
    pytester.makepyfile("from pytest_bdd import scenarios\nscenarios('demo.feature')\n")
    result = pytester.runpytest()
    result.assert_outcomes(failed=1)
    result.stdout.fnmatch_lines(["*Override the `agent` fixture in conftest.py*"])
