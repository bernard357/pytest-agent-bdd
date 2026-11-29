"""End to end: the real Pi, a scripted OpenAI-compatible endpoint, no credentials.

Skipped when Pi is not installed. Set ``PI_EXECUTABLE`` to use a Pi that is not on the path.
This is the test that notices when a new Pi release changes the event stream.
"""

import os
import shutil

import pytest
from pi_server import MODEL_ID, ScriptedServer, write_agent_dir

from pytest_agent_bdd.integrations.pi import PiAdapter, PiAgent

PI = os.environ.get("PI_EXECUTABLE") or shutil.which("pi")

pytestmark = pytest.mark.skipif(PI is None, reason="the pi program is not installed")


def agent_for(tmp_path, server, tools):
    work = tmp_path / "work"
    work.mkdir()
    (work / "notes.txt").write_text("hi\n", encoding="utf-8")
    return PiAgent(
        cwd=work,
        executable=PI or "pi",
        provider="scripted",
        model=MODEL_ID,
        tools=tools,
        agent_dir=write_agent_dir(tmp_path / "agent", server.base_url),
        timeout_s=120,
    )


def test_a_read_tool_call_is_observed(tmp_path):
    turns = [
        ("tool", "read", {"path": "notes.txt"}, "call_1"),
        ("text", "The file says hi."),
    ]
    with ScriptedServer(turns) as server:
        agent = agent_for(tmp_path, server, ["read", "grep", "find", "ls"])
        execution = PiAdapter(agent).run({"message": "Read notes.txt"})
    assert execution.succeeded, execution.error
    [call] = execution.tool_calls
    assert (call.name, call.arguments, call.result) == ("read", {"path": "notes.txt"}, "hi\n")
    assert execution.output == "The file says hi."
    assert execution.metadata["usage"]["requests"] == 2
    assert "Read notes.txt" in str(server.requests[0]["messages"])


def test_a_failing_tool_is_reported_on_the_call(tmp_path):
    turns = [
        ("tool", "read", {"path": "missing.txt"}, "call_1"),
        ("text", "It is missing."),
    ]
    with ScriptedServer(turns) as server:
        agent = agent_for(tmp_path, server, ["read"])
        execution = PiAdapter(agent).run("Read missing.txt")
    assert execution.succeeded, execution.error
    [call] = execution.tool_calls
    assert call.result is None
    assert "missing.txt" in call.error
