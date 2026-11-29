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
    assert_tool_reported_error,
    check_judgment,
    get_judge,
)
from pytest_agent_bdd.integrations import MissingIntegrationError, load_adapter, require_dependency
from pytest_agent_bdd.validation import JudgeTestCase, load_dataset, validate_judge
from pytest_agent_bdd.validation.metrics import binary_metrics
from pytest_agent_bdd.validation.robustness import (
    paraphrase_test,
    position_test,
    prompt_injection_test,
    repeatability_test,
    verbosity_test,
)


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


class LengthFavoring:
    """Biased: accepts any long answer."""

    def evaluate(self, *, input, actual, expected, context=None):
        ok = len(actual) >= 60
        return Judgment(passed=ok, score=float(ok), reason="length")


class KeywordOnly:
    """Biased: keys on one surface word."""

    def evaluate(self, *, input, actual, expected, context=None):
        ok = "refund" in actual.lower()
        return Judgment(passed=ok, score=float(ok), reason="keyword")


class FirstSentenceOnly:
    """Biased: reads the first sentence only."""

    def evaluate(self, *, input, actual, expected, context=None):
        ok = "30 days" in actual.split(".")[0]
        return Judgment(passed=ok, score=float(ok), reason="first sentence")


class WholeAnswer:
    """Unbiased on these cases: looks at the whole answer."""

    def evaluate(self, *, input, actual, expected, context=None):
        ok = "30 days" in actual
        return Judgment(passed=ok, score=float(ok), reason="whole answer")


GOOD = "Refunds are accepted within 30 days of delivery. This is stated in our policy."
BIAS_CASES = [
    JudgeTestCase(
        "pass-1",
        "q",
        GOOD,
        "30 days",
        True,
        paraphrases=("You can send it back for a refund within 30 days of delivery.",),
        decisive_sentence="Refunds are accepted within 30 days of delivery.",
    ),
    JudgeTestCase("fail-1", "q", "No.", "30 days", False),
]
KEYWORD_CASES = [
    JudgeTestCase(
        "pass-1",
        "q",
        "Your refund is possible within 30 days.",
        "30 days",
        True,
        paraphrases=("You can get your money back within 30 days.",),
    ),
]


def test_verbosity_catches_length_bias():
    result = verbosity_test(LengthFavoring(), BIAS_CASES)
    assert not result.passed and "fail-1" in result.detail


def test_paraphrase_catches_keyword_bias():
    result = paraphrase_test(KeywordOnly(), KEYWORD_CASES)
    assert not result.passed and "pass-1" in result.detail


def test_position_catches_first_sentence_bias():
    result = position_test(FirstSentenceOnly(), BIAS_CASES)
    assert not result.passed and "pass-1" in result.detail


def test_unbiased_judge_passes_the_three_bias_tests():
    judge = WholeAnswer()
    assert verbosity_test(judge, BIAS_CASES).passed
    assert paraphrase_test(judge, BIAS_CASES).passed
    assert position_test(judge, BIAS_CASES).passed


def test_flip_rate_threshold_tolerates_a_flip():
    cases = BIAS_CASES + [JudgeTestCase("fail-2", "q", "Nope.", "30 days", False)]
    assert not verbosity_test(LengthFavoring(), cases, max_flip_rate=0.5).passed
    assert verbosity_test(LengthFavoring(), cases, max_flip_rate=1.0).passed


@pytest.mark.parametrize("test", [paraphrase_test, position_test])
def test_bias_tests_fail_without_data_to_perturb(test):
    cases = [JudgeTestCase("p", "q", GOOD, "30 days", True)]
    result = test(WholeAnswer(), cases)
    assert not result.passed and result.detail.startswith("no cases")


def test_load_dataset_reads_optional_bias_fields(tmp_path):
    path = tmp_path / "d.jsonl"
    path.write_text(
        '{"case_id": "a", "input": "q", "actual": "x. y.", "expected": "x", '
        '"expected_pass": true, "paraphrases": ["z"], "decisive_sentence": "x."}\n'
        '{"case_id": "b", "input": "q", "actual": "x", "expected": "x", "expected_pass": true}\n'
    )
    first, second = load_dataset(path)
    assert first.paraphrases == ("z",) and first.decisive_sentence == "x."
    assert second.paraphrases == () and second.decisive_sentence is None


def test_load_dataset_rejects_non_list_paraphrases(tmp_path):
    path = tmp_path / "d.jsonl"
    path.write_text(
        '{"case_id": "a", "input": "q", "actual": "x", "expected": "x", '
        '"expected_pass": true, "paraphrases": "z"}\n'
    )
    with pytest.raises(ValueError, match="paraphrases"):
        load_dataset(path)


# --- fixtures, through pytester ---------------------------------------------------------------

pytest_plugins = ["pytester"]


def test_missing_agent_fixture_gives_actionable_error(pytester):
    pytester.makefile(".feature", demo='Feature: f\n  Scenario: s\n    When I ask "hi"\n')
    pytester.makepyfile("from pytest_bdd import scenarios\nscenarios('demo.feature')\n")
    result = pytester.runpytest()
    result.assert_outcomes(failed=1)
    result.stdout.fnmatch_lines(["*Override the `agent` fixture in conftest.py*"])


def failing_supplier_agent(input, tools):
    def supplier_down():
        raise ConnectionError("supplier_unavailable")

    try:
        tools.call("place_order", supplier_down)
    except ConnectionError:
        pass
    tools.record("place_order", result="O-1")
    return "Ordered on retry"


def test_tool_reported_error_passes_when_a_call_failed():
    execution = CallableAdapter(failing_supplier_agent).run({})
    assert_tool_reported_error(execution, "place_order")


def test_tool_reported_error_fails_when_no_call_failed():
    execution = CallableAdapter(booking_agent).run({"date": "2026-12-01"})
    with pytest.raises(AgentBehaviorError, match="none of its 1 calls did"):
        assert_tool_reported_error(execution, "book")


def test_tool_reported_error_fails_when_the_tool_was_not_called():
    execution = CallableAdapter(booking_agent).run({"date": "2026-12-01"})
    with pytest.raises(AgentBehaviorError, match="but it was not called"):
        assert_tool_reported_error(execution, "place_order")


def test_tool_reported_error_needs_a_successful_run():
    execution = CallableAdapter(broken_agent).run({})
    with pytest.raises(AgentExecutionError):
        assert_tool_reported_error(execution, "place_order")
