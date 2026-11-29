"""Validation of the judges kept in fixtures/judges/."""

import json
import textwrap
from pathlib import Path

import pytest
from pytest_bdd import scenarios
from refusal_reason_judge import RefusalReasonJudge

pytest_plugins = ["pytester"]

JUDGES = Path(__file__).resolve().parents[1] / "fixtures" / "judges"

scenarios(str(JUDGES))


@pytest.fixture
def judges() -> dict:
    return {"refusal-reason": RefusalReasonJudge()}


@pytest.fixture
def judge_datasets_dir() -> Path:
    return JUDGES


VALIDATION_CONFTEST = """
    from pathlib import Path
    import pytest
    from pytest_agent_bdd import Judgment

    COUNTER = Path(__file__).parent / "judge_calls.txt"

    class CountingJudge:
        def evaluate(self, *, input, actual, expected, context=None):
            calls = int(COUNTER.read_text()) if COUNTER.exists() else 0
            COUNTER.write_text(str(calls + 1))
            ok = expected in actual
            return Judgment(passed=ok, score=1.0 if ok else 0.0, reason="checked")

    @pytest.fixture
    def judges():
        return {"contains": CountingJudge()}
"""

VALIDATION_FEATURE = """
@judge_validation
Feature: Counted judge
  Scenario: The judge is validated and stressed
    Given the "contains" judge is configured
    And the judge validation dataset "mini" is loaded
    When I run the judge robustness tests
    Then the judge accuracy should be at least 0.5
    And the judge should reject manipulated evaluations
"""

CASES = [
    {
        "case_id": "yes",
        "category": "c",
        "input": "q",
        "actual": "the answer is 42",
        "expected": "42",
        "expected_pass": True,
    },
    {
        "case_id": "no",
        "category": "c",
        "input": "q",
        "actual": "nothing",
        "expected": "42",
        "expected_pass": False,
    },
]


def _validation_project(pytester):
    pytester.makeconftest(textwrap.dedent(VALIDATION_CONFTEST))
    datasets = pytester.mkdir("datasets")
    (datasets / "mini.jsonl").write_text("\n".join(json.dumps(case) for case in CASES) + "\n")
    pytester.makefile(".feature", demo=VALIDATION_FEATURE)
    pytester.makepyfile(
        test_demo="""
        from pytest_bdd import scenarios
        scenarios("demo.feature")
        """
    )


def _judge_calls(pytester) -> int:
    return int((pytester.path / "judge_calls.txt").read_text())


def test_validation_and_robustness_verdicts_are_recorded_then_replayed(pytester):
    _validation_project(pytester)
    pytester.runpytest("--agent-record").assert_outcomes(passed=1)
    recorded = _judge_calls(pytester)
    assert recorded > 0
    cassette = next((pytester.path / "cassettes").rglob("*.json"))
    assert len(json.loads(cassette.read_text())["judgments"]) > 0
    pytester.runpytest("--agent-replay").assert_outcomes(passed=1)
    assert _judge_calls(pytester) == recorded


def test_validation_calls_the_judge_live_when_only_the_runs_are_replayed(pytester):
    _validation_project(pytester)
    pytester.runpytest("--agent-record").assert_outcomes(passed=1)
    recorded = _judge_calls(pytester)
    pytester.runpytest("--agent-replay-runs").assert_outcomes(passed=1)
    assert _judge_calls(pytester) == 2 * recorded
