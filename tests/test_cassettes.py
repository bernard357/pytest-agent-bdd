import json
import textwrap

import pytest

from pytest_agent_bdd import AgentExecution, ToolCall
from pytest_agent_bdd.cassettes import (
    CassetteError,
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

FEATURE = """
    Feature: Recorded support
      Scenario: Ask once
        When I ask "hi"
        Then the response should mention "answer 1"
        And the agent should invoke the "lookup" tool
"""


def _project(pytester, test_body=None, feature=False):
    pytester.makeconftest(textwrap.dedent(CONFTEST))
    if feature:
        pytester.makefile(".feature", demo=textwrap.dedent(FEATURE))
        pytester.makepyfile(
            test_demo="""
            from pytest_bdd import scenarios

            scenarios("demo.feature")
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
    result.stdout.fnmatch_lines(["*No cassette*cassettes*ask-once.json*--agent-record=new*"])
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
    result.stdout.fnmatch_lines(["*has no recording*--agent-record=new*"])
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


def test_record_and_replay_together_are_rejected(pytester):
    _project(pytester, feature=True)
    result = pytester.runpytest("--agent-record=new", "--agent-replay")
    assert result.ret != 0
    result.stderr.fnmatch_lines(["*cannot be combined*"])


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
