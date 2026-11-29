from pathlib import Path

import pytest

from pytest_agent_bdd import AgentBehaviorError, AgentExecution, assert_pass_rate
from pytest_agent_bdd.models import FAILED, ToolCall

pytest_plugins = ["pytester"]


def _runs(flaky_agent, n):
    return [flaky_agent.run({"message": "refund"}) for _ in range(n)]


def _mentions_eligible(execution: AgentExecution) -> bool:
    return "eligible" in str(execution.output).lower()


def test_threshold_met_passes(flaky_agent):
    assert_pass_rate(_runs(flaky_agent, 6), _mentions_eligible, 4 / 6)


def test_boundary_is_inclusive(flaky_agent):
    executions = _runs(flaky_agent, 3)  # 2 of 3 succeed
    assert_pass_rate(executions, _mentions_eligible, 2 / 3)
    with pytest.raises(AgentBehaviorError):
        assert_pass_rate(executions, _mentions_eligible, 0.7)


def test_failed_runs_count_as_not_passing_and_are_reported(flaky_agent):
    executions = _runs(flaky_agent, 6)
    with pytest.raises(AgentBehaviorError) as info:
        assert_pass_rate(executions, _mentions_eligible, 1.0, "mention 'eligible'")
    message = str(info.value)
    assert "only 4 of 6" in message
    assert message.count("--- run ") == 6
    assert message.count(": FAIL ---") == 2
    assert "simulated failure on call 3" in message
    assert "check_refund_eligibility" in message


def test_predicate_assertion_error_counts_as_failure(flaky_agent):
    def strict(execution):
        assert "never" in str(execution.output)

    with pytest.raises(AgentBehaviorError):
        assert_pass_rate(_runs(flaky_agent, 2), strict, 0.5)


@pytest.mark.parametrize("ratio", [-0.1, 1.1])
def test_invalid_ratio_is_rejected(ratio):
    execution = AgentExecution(input="x", output="ok")
    with pytest.raises(ValueError, match="between 0 and 1"):
        assert_pass_rate([execution], lambda e: True, ratio)


def test_no_execution_is_rejected():
    with pytest.raises(ValueError, match="at least once"):
        assert_pass_rate([], lambda e: True, 0.5)


def test_failed_status_is_not_passing():
    failed = AgentExecution(input="x", output="ok", status=FAILED)
    with pytest.raises(AgentBehaviorError):
        assert_pass_rate([failed], lambda e: True, 1.0)
    ok = AgentExecution(input="x", tool_calls=[ToolCall("t")])
    assert_pass_rate([ok], lambda e: bool(e.calls_to("t")), 1.0)


FEATURE = """\
Feature: pass rate
  Scenario: {name}
    When I ask "refund" {n} times
    Then {then}
"""


def _run_feature(pytester, then, n=6, judges=False):
    pytester.makefile(".feature", demo=FEATURE.format(name="s", n=n, then=then))
    pytester.makepyfile(
        """
        import pytest
        from pytest_bdd import scenarios
        from pytest_agent_bdd import Judgment
        from flaky_agent import FlakyAgent
        from pytest_agent_bdd import CallableAdapter

        scenarios("demo.feature")

        class Always:
            def evaluate(self, *, input, actual, expected, context=None):
                return Judgment(passed=expected in actual, score=1.0, reason="r")

        @pytest.fixture
        def agent():
            return CallableAdapter(FlakyAgent())

        @pytest.fixture
        def judges():
            return {"j": Always()}
        """
    )
    return pytester.runpytest()


@pytest.fixture(autouse=True)
def _expose_flaky_agent(pytester):
    pytester.syspathinsert(Path(__file__).parent)


@pytest.mark.parametrize(
    "then",
    [
        "at least 4 of the runs should respond successfully",
        "at least 66% of the runs should respond successfully",
        'at least 4 of the runs should mention "eligible"',
        'at least 66.6% of the runs should mention "eligible"',
        'at least 4 of the runs should invoke the "check_refund_eligibility" tool',
        'at least 60% of the runs should invoke the "check_refund_eligibility" tool',
        'at least 4 of the runs should not invoke the "process_refund" tool',
        'at least 66% of the runs should not invoke the "process_refund" tool',
    ],
)
def test_aggregate_steps_pass(pytester, then):
    _run_feature(pytester, then).assert_outcomes(passed=1)


@pytest.mark.parametrize(
    "then, outcome",
    [
        ('at least 4 of the runs should pass evaluation by "j" against "refund"', "passed"),
        ('at least 60% of the runs should pass evaluation by "j" against "refund"', "passed"),
        ('at least 1 of the runs should pass evaluation by "j" against "zzz"', "failed"),
    ],
)
def test_judge_steps(pytester, then, outcome):
    _run_feature(pytester, then).assert_outcomes(**{outcome: 1})


def test_threshold_not_met_reports_each_run(pytester):
    result = _run_feature(pytester, "at least 5 of the runs should respond successfully")
    result.assert_outcomes(failed=1)
    result.stdout.fnmatch_lines(["*only 4 of 6*", "*--- run 3/6: FAIL ---*"])


@pytest.mark.parametrize(
    "then, text",
    [
        ("at least 7 of the runs should respond successfully", "impossible"),
        ("at least 120% of the runs should respond successfully", "outside 0-100"),
    ],
)
def test_impossible_thresholds_are_rejected(pytester, then, text):
    result = _run_feature(pytester, then)
    result.assert_outcomes(failed=1)
    result.stdout.fnmatch_lines([f"*{text}*"])


def test_zero_runs_is_rejected(pytester):
    result = _run_feature(pytester, "at least 0 of the runs should respond successfully", n=0)
    result.assert_outcomes(failed=1)
    result.stdout.fnmatch_lines(["*at least once*"])


def test_single_run_steps_still_work_after_repeats(pytester):
    then = 'the response should mention "Eligible"'
    _run_feature(pytester, then, n=2).assert_outcomes(passed=1)


def test_agent_is_run_n_times_step(pytester):
    pytester.makefile(
        ".feature",
        demo="Feature: f\n  Scenario: s\n    When the agent is run 3 times\n"
        "    Then at least 2 of the runs should respond successfully\n",
    )
    pytester.makepyfile(
        """
        import pytest
        from pytest_bdd import scenarios
        from pytest_agent_bdd import CallableAdapter
        from flaky_agent import FlakyAgent

        scenarios("demo.feature")

        @pytest.fixture
        def agent():
            return CallableAdapter(FlakyAgent())
        """
    )
    pytester.runpytest().assert_outcomes(passed=1)
