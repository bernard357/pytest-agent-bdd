"""OpenAIAgentsAdapter with a scripted stub model: offline, deterministic."""

import importlib
import sys

import pytest

pytest.importorskip("agents")

from agents import Agent, function_tool  # noqa: E402
from openai_agents_stub import StubModel, message, tool_call  # noqa: E402

from pytest_agent_bdd.integrations import (  # noqa: E402
    MissingIntegrationError,
    load_adapter,
)
from pytest_agent_bdd.integrations.openai_agents import OpenAIAgentsAdapter  # noqa: E402


# region tools
@function_tool
def lookup_order(order_id: str) -> str:
    return f"order {order_id} found"


@function_tool
def process_refund(order_id: str) -> str:
    return f"refund for {order_id} issued"


# endregion tools


@function_tool
def failing_tool(order_id: str) -> str:
    raise ValueError("backend down")


def make_agent(*turns, tools=(), **kwargs) -> Agent:
    return Agent(name="support", model=StubModel(*turns), tools=list(tools), **kwargs)


def kinds(execution) -> list[str]:
    return [event["event"] for event in execution.trace]


def test_plain_answer():
    execution = OpenAIAgentsAdapter(make_agent([message("Hello")])).run("hi")
    assert execution.succeeded
    assert execution.output == "Hello"
    assert execution.tool_calls == []
    assert kinds(execution) == ["run_started", "message", "run_finished"]
    assert execution.metadata["usage"]["total_tokens"] == 5


def test_scenario_dict_input_is_sent_to_the_sdk_as_text():
    seen = []

    class Recording(StubModel):
        async def get_response(self, system_instructions, input, *args, **kwargs):
            seen.append(input)
            return await super().get_response(system_instructions, input, *args, **kwargs)

    agent = Agent(name="support", model=Recording([message("ok")]))
    OpenAIAgentsAdapter(agent).run({"message": "refund ORD-1", "locale": "fr"})
    assert seen == [[{"content": "refund ORD-1", "role": "user"}]]


def test_single_tool_call_with_arguments_and_output():
    agent = make_agent(
        [tool_call("lookup_order", '{"order_id": "ORD-1"}', "c1")],
        [message("done")],
        tools=[lookup_order],
    )
    execution = OpenAIAgentsAdapter(agent).run("where is ORD-1?")
    (call,) = execution.tool_calls
    assert (call.name, call.arguments) == ("lookup_order", {"order_id": "ORD-1"})
    assert call.result == "order ORD-1 found"
    assert call.error is None
    assert kinds(execution) == [
        "run_started",
        "tool_call",
        "tool_output",
        "message",
        "run_finished",
    ]
    assert execution.metadata["usage"]["requests"] == 2


def test_two_tools_keep_invocation_order():
    agent = make_agent(
        [
            tool_call("lookup_order", '{"order_id": "ORD-1"}', "c1"),
            tool_call("process_refund", '{"order_id": "ORD-1"}', "c2"),
        ],
        [message("done")],
        tools=[lookup_order, process_refund],
    )
    execution = OpenAIAgentsAdapter(agent).run("refund ORD-1")
    assert [call.name for call in execution.tool_calls] == ["lookup_order", "process_refund"]
    assert execution.tool_calls[1].result == "refund for ORD-1 issued"


def test_tool_error_is_reported_on_the_tool_call():
    agent = make_agent(
        [tool_call("failing_tool", '{"order_id": "ORD-1"}', "c1")],
        [message("sorry")],
        tools=[failing_tool],
    )
    execution = OpenAIAgentsAdapter(agent).run("go")
    assert execution.succeeded
    (call,) = execution.tool_calls
    assert call.error and call.result is None
    assert any(event.get("error") for event in execution.trace if event["event"] == "tool_output")


def test_handoff_becomes_a_trace_event():
    billing = Agent(name="billing", model=StubModel([message("billing here")]))
    triage = Agent(
        name="triage",
        model=StubModel([tool_call("transfer_to_billing", "{}", "h1")]),
        handoffs=[billing],
    )
    execution = OpenAIAgentsAdapter(triage).run("my invoice")
    assert execution.output == "billing here"
    assert execution.tool_calls == []
    (handoff,) = [event for event in execution.trace if event["event"] == "handoff"]
    assert (handoff["source"], handoff["target"]) == ("triage", "billing")


def test_model_exception_is_reported_not_raised():
    execution = OpenAIAgentsAdapter(make_agent()).run("hi")
    assert not execution.succeeded
    assert execution.status == "failed"
    assert isinstance(execution.error, RuntimeError)
    assert kinds(execution)[-1] == "run_finished"


def test_max_turns_failure_keeps_the_partial_trace():
    agent = make_agent(
        [tool_call("lookup_order", '{"order_id": "ORD-1"}', "c1")],
        [message("never reached")],
        tools=[lookup_order],
    )
    execution = OpenAIAgentsAdapter(agent, max_turns=1).run("go")
    assert execution.status == "failed"
    assert type(execution.error).__name__ == "MaxTurnsExceeded"
    assert [call.name for call in execution.tool_calls] == ["lookup_order"]
    assert execution.metadata["usage"]["requests"] == 1


def test_load_adapter_resolves_the_integration():
    assert load_adapter("openai-agents") is OpenAIAgentsAdapter


def test_missing_sdk_gives_an_actionable_error(monkeypatch):
    monkeypatch.setattr("pytest_agent_bdd.integrations._dependencies.find_spec", lambda name: None)
    monkeypatch.delitem(sys.modules, "pytest_agent_bdd.integrations.openai_agents")
    with pytest.raises(MissingIntegrationError, match=r"pytest-agent-bdd\[openai-agents\]"):
        importlib.import_module("pytest_agent_bdd.integrations.openai_agents")
