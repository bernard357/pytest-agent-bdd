import json
import re
import textwrap

import pytest

from pytest_agent_bdd import AgentExecution, ToolCall
from pytest_agent_bdd.cassettes import (
    CassetteError,
    cassette_path,
    execution_to_json_dict,
    hash_input,
    slugify,
)
from pytest_agent_bdd.models import FAILED, ReplayedAgentError

pytest_plugins = ["pytester"]

CONFTEST = """
    from pathlib import Path

    import pytest

    from pytest_agent_bdd import CallableAdapter

    COUNTER = Path(__file__).parent / "calls.txt"


    def calls() -> int:
        return int(COUNTER.read_text()) if COUNTER.exists() else 0


    def support_agent(input, tools):
        COUNTER.write_text(str(calls() + 1))
        message = input.get("message")
        if message == "crash":
            raise RuntimeError("boom")
        if message == "opaque":
            return object()
        tools.call("lookup", lambda order: {"found": True}, order="ORD-1")
        return f"answer {calls()} to {message}"


    @pytest.fixture
    def agent():
        return CallableAdapter(support_agent)
"""


def _project(pytester, test_body=None, feature=False):
    pytester.makeconftest(textwrap.dedent(CONFTEST))
    if feature:
        pytester.copy_example("features/recorded-support.feature")
        pytester.makepyfile(
            test_demo="""
            from pytest_bdd import scenarios

            scenarios("recorded-support.feature")
            """
        )
    if test_body:
        pytester.makepyfile(test_plain=textwrap.dedent(test_body))


def _calls(pytester) -> int:
    path = pytester.path / "calls.txt"
    return int(path.read_text()) if path.exists() else 0


def test_record_then_replay_gives_the_same_assertions(pytester):
    _project(pytester, feature=True)

    recorded = pytester.runpytest("--agent-record=new")
    recorded.assert_outcomes(passed=1)
    cassette = pytester.path / "cassettes" / "recorded-support" / "ask-once.json"
    assert cassette.exists()
    assert _calls(pytester) == 1

    replayed = pytester.runpytest("--agent-replay")
    replayed.assert_outcomes(passed=1)
    assert _calls(pytester) == 1


def test_failed_run_round_trips(pytester):
    _project(
        pytester,
        """
        def test_crash(agent_session):
            execution = agent_session.run({"message": "crash"})
            assert execution.status == "failed"
            assert "boom" in str(execution.error)
            assert "RuntimeError: boom" in execution.summary()
        """,
    )
    pytester.runpytest("--agent-record=new").assert_outcomes(passed=1)
    pytester.runpytest("--agent-replay").assert_outcomes(passed=1)
    assert _calls(pytester) == 1
    cassette = pytester.path / "cassettes" / "test-plain" / "test-crash.json"
    stored = json.loads(cassette.read_text())["executions"][0]["execution"]
    assert stored["error"] == {"type": "RuntimeError", "message": "boom"}


def test_missing_cassette_fails_with_a_clear_message(pytester):
    _project(pytester, feature=True)
    result = pytester.runpytest("--agent-replay")
    result.assert_outcomes(failed=1)
    result.stdout.fnmatch_lines(["*No cassette*cassettes*ask-once.json*--agent-record*"])
    assert _calls(pytester) == 0


def test_input_without_recording_fails_in_replay(pytester):
    _project(
        pytester,
        """
        def test_two_inputs(agent_session):
            agent_session.run({"message": "a"})
        """,
    )
    pytester.runpytest("--agent-record=new").assert_outcomes(passed=1)
    _project(
        pytester,
        """
        def test_two_inputs(agent_session):
            agent_session.run({"message": "a"})
            agent_session.run({"message": "b"})
        """,
    )
    result = pytester.runpytest("--agent-replay")
    result.assert_outcomes(failed=1)
    result.stdout.fnmatch_lines(["*has no recording*--agent-record*"])
    assert _calls(pytester) == 1


def test_repeated_runs_replay_in_order(pytester):
    _project(
        pytester,
        """
        def test_three_runs(agent_session):
            outputs = [agent_session.run({"message": "hi"}).output for _ in range(3)]
            assert outputs == ["answer 1 to hi", "answer 2 to hi", "answer 3 to hi"]
        """,
    )
    pytester.runpytest("--agent-record=new").assert_outcomes(passed=1)
    pytester.runpytest("--agent-replay").assert_outcomes(passed=1)
    assert _calls(pytester) == 3


def test_new_mode_runs_live_only_for_inputs_without_recording(pytester):
    _project(
        pytester,
        """
        def test_one(agent_session):
            agent_session.run({"message": "a"})
        """,
    )
    pytester.runpytest("--agent-record=new").assert_outcomes(passed=1)
    _project(
        pytester,
        """
        def test_one(agent_session):
            agent_session.run({"message": "a"})
            agent_session.run({"message": "b"})
        """,
    )
    pytester.runpytest("--agent-record=new").assert_outcomes(passed=1)
    assert _calls(pytester) == 2
    pytester.runpytest("--agent-record=new").assert_outcomes(passed=1)
    assert _calls(pytester) == 2


def test_all_mode_records_again(pytester):
    _project(
        pytester,
        """
        def test_one(agent_session):
            agent_session.run({"message": "a"})
        """,
    )
    pytester.runpytest("--agent-record=new").assert_outcomes(passed=1)
    pytester.runpytest("--agent-record=all").assert_outcomes(passed=1)
    assert _calls(pytester) == 2
    cassette = pytester.path / "cassettes" / "test-plain" / "test-one.json"
    assert len(json.loads(cassette.read_text())["executions"]) == 1


def test_non_serializable_value_fails_at_record_time(pytester):
    _project(
        pytester,
        """
        def test_opaque(agent_session):
            agent_session.run({"message": "opaque"})
        """,
    )
    result = pytester.runpytest("--agent-record=new")
    result.assert_outcomes(failed=1)
    result.stdout.fnmatch_lines(["*field 'output' is not JSON-serializable*"])
    assert not (pytester.path / "cassettes").exists()


def test_cassette_dir_ini_option(pytester):
    _project(pytester, feature=True)
    pytester.makeini("[pytest]\nagent_cassette_dir = recorded\n")
    pytester.runpytest("--agent-record=new").assert_outcomes(passed=1)
    assert (pytester.path / "recorded" / "recorded-support" / "ask-once.json").exists()


def test_execution_dict_round_trip():
    execution = AgentExecution(
        input={"message": "hi"},
        output="ok",
        tool_calls=[ToolCall("lookup", {"order": "ORD-1"}, {"found": True}, None)],
        trace=[{"event": "tool_call", "tool": "lookup"}],
        initial_state={"a": 1},
        final_state={"a": 2},
        status=FAILED,
        error=ValueError("bad"),
        metadata={"duration_s": 0.5},
    )
    restored = AgentExecution.from_dict(json.loads(json.dumps(execution.to_dict())))
    assert isinstance(restored.error, ReplayedAgentError)
    assert (restored.error.type_name, restored.error.message) == ("ValueError", "bad")
    assert restored.tool_calls == execution.tool_calls
    assert restored.summary() == execution.summary()
    assert restored.status == FAILED
    assert restored.metadata == {"duration_s": 0.5}


def test_input_hash_ignores_key_order():
    assert hash_input({"a": 1, "b": 2}) == hash_input({"b": 2, "a": 1})
    assert hash_input({"a": 1}) != hash_input({"a": 2})


def test_slugify():
    assert slugify("Ask once: the 30-day rule!") == "ask-once-the-30-day-rule"
    assert slugify("???") == "unnamed"


def test_models_in_states_are_stored_as_their_dump():
    class Message:
        def __init__(self, text):
            self.text = text

        def model_dump(self):
            return {"type": "ai", "content": self.text}

    execution = AgentExecution(input="hi", final_state={"messages": [Message("yo")]})
    data = execution_to_json_dict(execution)
    assert data["final_state"] == {"messages": [{"type": "ai", "content": "yo"}]}


def test_non_json_output_is_still_rejected():
    with pytest.raises(CassetteError, match="field 'output'"):
        execution_to_json_dict(AgentExecution(input="hi", output=object()))


JUDGE_CONFTEST = (
    CONFTEST
    + """
    from pytest_agent_bdd import Judgment

    JUDGE_COUNTER = Path(__file__).parent / "judge_calls.txt"

    def judge_calls() -> int:
        return int(JUDGE_COUNTER.read_text()) if JUDGE_COUNTER.exists() else 0

    class CountingJudge:
        version = "7"

        def evaluate(self, *, input, actual, expected, context=None):
            JUDGE_COUNTER.write_text(str(judge_calls() + 1))
            ok = expected in actual
            return Judgment(passed=ok, score=1.0 if ok else 0.0, reason="checked")

    class AlternatingJudge:
        def evaluate(self, *, input, actual, expected, context=None):
            JUDGE_COUNTER.write_text(str(judge_calls() + 1))
            ok = judge_calls() % 2 == 1
            return Judgment(passed=ok, score=1.0 if ok else 0.0, reason="alternates")

    @pytest.fixture
    def judges():
        return {"contains": CountingJudge(), "alternating": AlternatingJudge()}
"""
)

JUDGED = """
Feature: Judged support
  Scenario: Judged once
    When I ask "hi"
    Then the response should pass evaluation by "contains" against "answer"
"""

OUTLINE = """
Feature: Matrix
  Scenario Outline: Same input twice
    When I ask "hi"
    Then the response should mention "<word>"

    Examples:
      | word     |
      | answer 1 |
      | answer 2 |
"""


def _scenarios_project(pytester, gherkin, conftest=JUDGE_CONFTEST):
    pytester.makeconftest(textwrap.dedent(conftest))
    pytester.makefile(".feature", demo=gherkin)
    pytester.makepyfile(
        test_demo="""
        from pytest_bdd import scenarios
        scenarios("demo.feature")
        """
    )


def _judge_calls(pytester) -> int:
    path = pytester.path / "judge_calls.txt"
    return int(path.read_text()) if path.exists() else 0


def _stored(pytester, relative):
    return json.loads((pytester.path / "cassettes" / relative).read_text())


def test_each_row_of_a_scenario_outline_has_its_own_cassette(pytester):
    _scenarios_project(pytester, OUTLINE)
    pytester.runpytest("--agent-record").assert_outcomes(passed=2)
    files = sorted(path.name for path in (pytester.path / "cassettes" / "matrix").iterdir())
    assert len(files) == 2
    pytester.runpytest("--agent-replay").assert_outcomes(passed=2)
    assert _calls(pytester) == 2


def test_each_case_of_a_parametrized_test_has_its_own_cassette(pytester):
    _project(
        pytester,
        """
        import pytest

        @pytest.mark.parametrize("message", ["a", "b"])
        def test_two(agent_session, message):
            assert agent_session.run({"message": message}).output.endswith(message)
        """,
    )
    pytester.runpytest("--agent-record").assert_outcomes(passed=2)
    folder = pytester.path / "cassettes" / "test-plain"
    assert sorted(path.name for path in folder.iterdir()) == ["test-two-a.json", "test-two-b.json"]
    pytester.runpytest("--agent-replay").assert_outcomes(passed=2)
    assert _calls(pytester) == 2


def test_cassette_path_adds_the_parameter_id_only_when_there_is_one():
    base = pytest.importorskip("pathlib").Path("base")
    assert cassette_path(base, "Feat", "Scen") == base / "feat" / "scen.json"
    assert cassette_path(base, "Feat", "Scen", "out of stock-2") == (
        base / "feat" / "scen-out-of-stock-2.json"
    )


def test_agent_record_without_value_means_new(pytester):
    _project(pytester, feature=True)
    pytester.runpytest("--agent-record").assert_outcomes(passed=1)
    pytester.runpytest("--agent-record").assert_outcomes(passed=1)
    assert _calls(pytester) == 1


def test_without_option_the_agent_runs_live_and_nothing_is_saved(pytester):
    _scenarios_project(pytester, JUDGED)
    pytester.runpytest().assert_outcomes(passed=1)
    assert (_calls(pytester), _judge_calls(pytester)) == (1, 1)
    assert not (pytester.path / "cassettes").exists()


def test_replay_calls_neither_the_agent_nor_the_judge(pytester):
    _scenarios_project(pytester, JUDGED)
    pytester.runpytest("--agent-record").assert_outcomes(passed=1)
    pytester.runpytest("--agent-replay").assert_outcomes(passed=1)
    assert (_calls(pytester), _judge_calls(pytester)) == (1, 1)


def test_replay_runs_replays_the_agent_and_calls_the_judge(pytester):
    _scenarios_project(pytester, JUDGED)
    pytester.runpytest("--agent-record").assert_outcomes(passed=1)
    pytester.runpytest("--agent-replay-runs").assert_outcomes(passed=1)
    assert (_calls(pytester), _judge_calls(pytester)) == (1, 2)
    assert len(_stored(pytester, "judged-support/judged-once.json")["judgments"]) == 1


def test_replay_runs_with_record_records_the_missing_verdicts_only(pytester):
    _scenarios_project(pytester, JUDGED)
    pytester.runpytest("--agent-record").assert_outcomes(passed=1)
    cassette = pytester.path / "cassettes" / "judged-support" / "judged-once.json"
    data = json.loads(cassette.read_text())
    data["judgments"] = []
    cassette.write_text(json.dumps(data))
    pytester.runpytest("--agent-replay-runs", "--agent-record").assert_outcomes(passed=1)
    assert (_calls(pytester), _judge_calls(pytester)) == (1, 2)
    assert len(_stored(pytester, "judged-support/judged-once.json")["judgments"]) == 1
    pytester.runpytest("--agent-replay-runs", "--agent-record").assert_outcomes(passed=1)
    assert (_calls(pytester), _judge_calls(pytester)) == (1, 2)


def test_replay_runs_with_record_all_records_the_verdicts_again(pytester):
    _scenarios_project(pytester, JUDGED)
    pytester.runpytest("--agent-record").assert_outcomes(passed=1)
    before = _stored(pytester, "judged-support/judged-once.json")["executions"]
    pytester.runpytest("--agent-replay-runs", "--agent-record=all").assert_outcomes(passed=1)
    assert (_calls(pytester), _judge_calls(pytester)) == (1, 2)
    after = _stored(pytester, "judged-support/judged-once.json")
    assert after["executions"] == before
    assert len(after["judgments"]) == 1


def test_record_all_records_the_runs_and_the_verdicts_again(pytester):
    _scenarios_project(pytester, JUDGED)
    pytester.runpytest("--agent-record").assert_outcomes(passed=1)
    pytester.runpytest("--agent-record=all").assert_outcomes(passed=1)
    assert (_calls(pytester), _judge_calls(pytester)) == (2, 2)
    stored = _stored(pytester, "judged-support/judged-once.json")
    assert (len(stored["executions"]), len(stored["judgments"])) == (1, 1)


def test_record_new_keeps_the_recorded_verdicts(pytester):
    _scenarios_project(pytester, JUDGED)
    pytester.runpytest("--agent-record").assert_outcomes(passed=1)
    pytester.runpytest("--agent-record").assert_outcomes(passed=1)
    assert (_calls(pytester), _judge_calls(pytester)) == (1, 1)


def test_replay_with_record_is_a_usage_error(pytester):
    _project(pytester, feature=True)
    for value in ("--agent-record", "--agent-record=all"):
        result = pytester.runpytest("--agent-replay", value)
        assert result.ret != 0
        result.stderr.fnmatch_lines(["*cannot be combined*--agent-replay-runs*"])
    assert _calls(pytester) == 0


def test_record_value_none_is_rejected(pytester):
    _project(pytester, feature=True)
    result = pytester.runpytest("--agent-record=none")
    assert result.ret != 0
    result.stderr.fnmatch_lines(["*invalid choice*"])


def test_verdicts_of_repeated_calls_replay_in_order(pytester):
    _project(
        pytester,
        """
        def test_alternating(recorded_judge):
            judge = recorded_judge("alternating")
            verdicts = [
                judge.evaluate(input="q", actual="a", expected="e").passed for _ in range(3)
            ]
            assert verdicts == [True, False, True]
        """,
    )
    pytester.makeconftest(textwrap.dedent(JUDGE_CONFTEST))
    pytester.runpytest("--agent-record").assert_outcomes(passed=1)
    pytester.runpytest("--agent-replay").assert_outcomes(passed=1)
    assert _judge_calls(pytester) == 3


def test_missing_verdict_fails_with_a_clear_message(pytester):
    body = """
        def test_judged(recorded_judge):
            judge = recorded_judge("contains")
            assert judge.evaluate(input="q", actual="a", expected="{expected}").passed is False
        """
    pytester.makeconftest(textwrap.dedent(JUDGE_CONFTEST))
    pytester.makepyfile(test_plain=textwrap.dedent(body.format(expected="e")))
    pytester.runpytest("--agent-record").assert_outcomes(passed=1)
    pytester.makepyfile(test_plain=textwrap.dedent(body.format(expected="other")))
    result = pytester.runpytest("--agent-replay")
    result.assert_outcomes(failed=1)
    result.stdout.fnmatch_lines(["*has no verdict of judge 'contains'*--agent-record*"])
    assert _judge_calls(pytester) == 1


def test_missing_cassette_fails_for_a_verdict_too(pytester):
    _scenarios_project(pytester, JUDGED)
    pytester.runpytest("--agent-replay-runs").assert_outcomes(failed=1)
    result = pytester.runpytest("--agent-replay")
    result.assert_outcomes(failed=1)
    result.stdout.fnmatch_lines(["*No cassette*judged-once.json*--agent-record*"])
    assert _judge_calls(pytester) == 0


def test_replay_never_builds_the_judges(pytester):
    _scenarios_project(pytester, JUDGED)
    pytester.runpytest("--agent-record").assert_outcomes(passed=1)
    pytester.makeconftest(
        textwrap.dedent(JUDGE_CONFTEST)
        + textwrap.dedent(
            """
            @pytest.fixture
            def judges():
                raise RuntimeError("credentials are missing")
            """
        )
    )
    pytester.runpytest("--agent-replay").assert_outcomes(passed=1)


def test_a_version_1_cassette_is_still_replayed(pytester):
    _project(pytester, feature=True)
    pytester.runpytest("--agent-record").assert_outcomes(passed=1)
    cassette = pytester.path / "cassettes" / "recorded-support" / "ask-once.json"
    data = json.loads(cassette.read_text())
    cassette.write_text(
        json.dumps({"version": 1, "executions": data["executions"]}, indent=2) + "\n"
    )
    pytester.runpytest("--agent-replay").assert_outcomes(passed=1)
    assert _calls(pytester) == 1


def test_a_cassette_has_a_version_and_metadata(pytester):
    _project(pytester, feature=True)
    pytester.makeconftest(
        textwrap.dedent(CONFTEST)
        + textwrap.dedent(
            """
            @pytest.fixture
            def recording_metadata():
                return {"model": "scripted-1"}
            """
        )
    )
    pytester.runpytest("--agent-record").assert_outcomes(passed=1)
    stored = _stored(pytester, "recorded-support/ask-once.json")
    assert stored["version"] == 2
    assert stored["metadata"]["model"] == "scripted-1"
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", stored["metadata"]["recorded_at"])


def test_replay_failure_shows_how_the_cassette_was_recorded(pytester):
    _project(
        pytester,
        """
        def test_one(agent_session):
            agent_session.run({"message": "a"})
        """,
    )
    pytester.makeconftest(
        textwrap.dedent(CONFTEST)
        + textwrap.dedent(
            """
            @pytest.fixture
            def recording_metadata():
                return {"model": "scripted-1"}
            """
        )
    )
    pytester.runpytest("--agent-record").assert_outcomes(passed=1)
    pytester.makepyfile(
        test_plain="""
        def test_one(agent_session):
            agent_session.run({"message": "b"})
        """
    )
    result = pytester.runpytest("--agent-replay")
    result.assert_outcomes(failed=1)
    result.stdout.fnmatch_lines(["*recorded with*model=scripted-1*recorded_at=*"])
