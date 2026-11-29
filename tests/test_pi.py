"""The Pi adapter, tested with a fake ``pi`` program that replays real recorded streams."""

import json
import time
from pathlib import Path

import pytest

from pytest_agent_bdd.cassettes import Cassette, execution_to_json_dict
from pytest_agent_bdd.integrations import load_adapter
from pytest_agent_bdd.integrations._dependencies import MissingIntegrationError
from pytest_agent_bdd.integrations.pi import (
    PiAdapter,
    PiAgent,
    build_command,
    parse_events,
    read_records,
)

HERE = Path(__file__).parent
FAKE = str(HERE / "pi_fake.py")
FIXTURES = HERE.parent / "fixtures" / "pi"


def make_agent(tmp_path, fixture="plain", mode="ok", **kwargs):
    env = {"PI_FAKE_FIXTURE": str(FIXTURES / f"{fixture}.jsonl"), "PI_FAKE_MODE": mode}
    env.update(kwargs.pop("env", {}))
    return PiAgent(cwd=tmp_path, executable=FAKE, env=env, **kwargs)


def run(tmp_path, fixture="plain", mode="ok", input="hello", **kwargs):
    return PiAdapter(make_agent(tmp_path, fixture, mode, **kwargs)).run(input)


def usage(input=0, output=0, total=0, cost=0.0):
    return {"input": input, "output": output, "totalTokens": total, "cost": {"total": cost}}


def assistant(text="", stop="stop", error=None, **fields):
    message = {"role": "assistant", "content": [{"type": "text", "text": text}], "stopReason": stop}
    message.update(fields)
    if error:
        message["errorMessage"] = error
    return {"type": "message_end", "message": message}


SETTLED = {"type": "agent_settled", "aborted": False}


def tool(call_id, name, args, text, error=False):
    return [
        {"type": "tool_execution_start", "toolCallId": call_id, "toolName": name, "args": args},
        {
            "type": "tool_execution_end",
            "toolCallId": call_id,
            "toolName": name,
            "result": {"content": [{"type": "text", "text": text}]},
            "isError": error,
        },
    ]


def test_a_plain_answer(tmp_path):
    execution = run(tmp_path, "plain")
    assert execution.succeeded
    assert execution.output == "Hello from Pi."
    assert execution.tool_calls == []
    assert execution.trace[0]["event"] == "run_started"
    assert execution.trace[-1]["event"] == "run_finished"


def test_a_tool_call_with_its_result(tmp_path):
    execution = run(tmp_path, "tool_call")
    assert execution.succeeded
    [call] = execution.tool_calls
    assert (call.name, call.arguments, call.result, call.error) == (
        "read",
        {"path": "notes.txt"},
        "hi\n",
        None,
    )
    assert execution.output == "The file says hi."


def test_a_tool_error_sets_the_error_of_the_call(tmp_path):
    execution = run(tmp_path, "tool_error")
    assert execution.succeeded
    [call] = execution.tool_calls
    assert call.result is None
    assert "ENOENT" in call.error and "missing.txt" in call.error


def test_two_tools_keep_their_order():
    records = [
        *tool("a", "grep", {"pattern": "x"}, "one"),
        *tool("b", "read", {"path": "y"}, "two"),
        assistant("done"),
        SETTLED,
    ]
    run_ = parse_events(records)
    assert [c.name for c in run_.tool_calls] == ["grep", "read"]
    assert [c.result for c in run_.tool_calls] == ["one", "two"]


def test_a_tool_that_never_finished_keeps_its_arguments():
    records = [
        {
            "type": "tool_execution_start",
            "toolCallId": "a",
            "toolName": "bash",
            "args": {"c": "ls"},
        },
        assistant("", stop="aborted"),
        SETTLED,
    ]
    [call] = parse_events(records).tool_calls
    assert (call.name, call.arguments, call.result, call.error) == ("bash", {"c": "ls"}, None, None)


def test_unicode_line_separators_inside_a_record_are_not_record_boundaries(tmp_path):
    execution = run(tmp_path, "plain", mode="u2028")
    assert execution.succeeded
    assert execution.output == "Hello from Pi.\u2028!"


def test_records_are_split_on_lf_only():
    raw = b'{"type":"a","x":"1\xe2\x80\xa82"}\r\n{"type":"b"}\n\n'
    records, problem = read_records(raw)
    assert problem is None
    assert [r["type"] for r in records] == ["a", "b"]
    assert records[0]["x"] == "1\u20282"


@pytest.mark.parametrize(
    ("stop", "fragment"),
    [("error", "boom"), ("aborted", "aborted"), ("length", "token limit")],
)
def test_a_failing_stop_reason_fails_the_run(stop, fragment):
    run_ = parse_events([assistant("partial", stop=stop, error="boom"), SETTLED])
    assert fragment in run_.problem
    assert run_.output == "partial"


def test_a_model_error_is_reported_with_its_retries(tmp_path):
    execution = run(tmp_path, "model_error")
    assert not execution.succeeded
    assert execution.status == "failed"
    assert "Connection error" in str(execution.error)
    assert [e["event"] for e in execution.trace].count("retry") == 3


def test_a_retry_followed_by_success_completes():
    records = [
        assistant("", stop="error", error="overloaded"),
        {"type": "auto_retry_start", "attempt": 1, "errorMessage": "overloaded"},
        assistant("fine", stop="stop"),
        SETTLED,
    ]
    run_ = parse_events(records)
    assert run_.problem is None
    assert run_.output == "fine"
    assert run_.metadata["usage"]["requests"] == 2


def test_an_aborted_run_fails():
    run_ = parse_events([assistant("x"), {"type": "agent_settled", "aborted": True}])
    assert run_.problem == "the run was aborted"


def test_a_non_zero_exit_fails_and_keeps_stderr(tmp_path):
    execution = run(tmp_path, "tool_call", mode="exit")
    assert execution.status == "failed"
    assert "status 3" in str(execution.error)
    assert "boom: pi crashed" in str(execution.error)
    assert [c.name for c in execution.tool_calls] == ["read"]


@pytest.mark.slow
def test_a_timeout_fails_the_run_and_kills_the_process(tmp_path):
    started = time.monotonic()
    execution = run(tmp_path, mode="hang", timeout_s=0.5)
    assert execution.status == "failed"
    assert "did not finish within 0.5 seconds" in str(execution.error)
    assert time.monotonic() - started < 20


def test_a_missing_executable_is_an_installation_error(tmp_path):
    agent = PiAgent(cwd=tmp_path, executable="no-such-pi-program")
    with pytest.raises(MissingIntegrationError, match="npm install -g"):
        PiAdapter(agent).run("hello")


def test_a_missing_working_folder_is_a_configuration_error(tmp_path):
    agent = make_agent(tmp_path / "absent")
    with pytest.raises(ValueError, match="cwd"):
        PiAdapter(agent).run("hello")


def test_a_stream_without_agent_settled_fails(tmp_path):
    execution = run(tmp_path, "tool_call", mode="no_settled")
    assert execution.status == "failed"
    assert "agent_settled" in str(execution.error)
    assert [c.name for c in execution.tool_calls] == ["read"]


def test_a_malformed_record_fails_and_keeps_what_came_before(tmp_path):
    execution = run(tmp_path, "tool_call", mode="malformed")
    assert execution.status == "failed"
    assert "not valid JSON" in str(execution.error)


def test_usage_and_cost_are_summed_with_nested_tool_usage():
    records = [
        assistant("a", usage=usage(10, 5, 15, 0.01)),
        {"type": "message_end", "message": {"role": "toolResult", "usage": usage(2, 1, 3, 0.5)}},
        assistant("b", usage=usage(20, 5, 25, 0.02)),
        SETTLED,
    ]
    run_ = parse_events(records)
    assert run_.metadata["usage"] == {
        "requests": 2,
        "input_tokens": 32,
        "output_tokens": 11,
        "total_tokens": 43,
    }
    assert run_.metadata["cost_usd"] == pytest.approx(0.53)


def test_the_cost_is_omitted_when_pi_reports_zero(tmp_path):
    execution = run(tmp_path, "tool_call")
    assert "cost_usd" not in execution.metadata
    assert execution.metadata["usage"] == {
        "requests": 2,
        "input_tokens": 20,
        "output_tokens": 10,
        "total_tokens": 30,
    }


def test_pi_receives_the_message_of_the_input_as_its_prompt(tmp_path):
    argv = tmp_path / "argv.json"
    run(tmp_path, input={"message": "-dash first", "extra": 1}, env={"PI_FAKE_ARGV": str(argv)})
    received = json.loads(argv.read_text())
    assert received[-2:] == ["--", "-dash first"]


def test_another_input_shape_is_sent_as_json(tmp_path):
    argv = tmp_path / "argv.json"
    run(tmp_path, input={"order": 7}, env={"PI_FAKE_ARGV": str(argv)})
    assert json.loads(argv.read_text())[-1] == '{"order": 7}'


def test_a_factory_returning_a_pi_agent_is_accepted(tmp_path):
    agent = make_agent(tmp_path, "plain")
    assert PiAdapter(lambda: agent).run("hello").output == "Hello from Pi."


def test_the_command_line_has_safe_defaults_and_maps_every_option(tmp_path):
    agent = PiAgent(
        cwd=tmp_path,
        provider="p",
        model="m",
        thinking="low",
        tools=["read", "grep"],
        skills=["s1"],
        extensions=["e1"],
        system_prompt="sys",
        append_system_prompt="app",
        agent_dir="/a",
        extra_args=["--verbose"],
    )
    command = build_command(agent, "pi", "go")
    assert command[:6] == ["pi", "--mode", "json", "--no-session", "--offline", "--no-approve"]
    for flag, value in [
        ("--provider", "p"),
        ("--model", "m"),
        ("--thinking", "low"),
        ("--tools", "read,grep"),
        ("--skill", "s1"),
        ("--extension", "e1"),
        ("--system-prompt", "sys"),
        ("--append-system-prompt", "app"),
        ("--agent-dir", "/a"),
    ]:
        assert command[command.index(flag) + 1] == value
    assert command[-3:] == ["--verbose", "--", "go"]
    approved = build_command(PiAgent(cwd=tmp_path, approve=True), "pi", "go")
    assert "--approve" in approved and "--no-approve" not in approved


def test_the_integration_is_registered():
    assert load_adapter("pi") is PiAdapter


def test_a_recorded_pi_run_is_json_and_replays_without_pi(tmp_path):
    execution = run(tmp_path, "tool_call", input={"message": "read it"})
    data = execution_to_json_dict(execution)
    assert data["tool_calls"][0]["result"] == "hi\n"
    cassette = Cassette(tmp_path / "cassette.json")
    cassette.add({"message": "read it"}, execution)
    cassette.save()
    replayed = Cassette.load(tmp_path / "cassette.json").next_for({"message": "read it"})
    assert replayed.tool_calls == execution.tool_calls
    assert replayed.output == execution.output
