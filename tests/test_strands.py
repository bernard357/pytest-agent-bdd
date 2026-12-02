"""StrandsAdapter with a scripted stub model: offline, deterministic."""

import importlib
import sys

import pytest

pytest.importorskip("strands.types")

from strands import Agent, tool  # noqa: E402
from strands_stub import StubModel, text_turn, tool_turn  # noqa: E402

from pytest_agent_bdd.integrations import (  # noqa: E402
    MissingIntegrationError,
    load_adapter,
)
from pytest_agent_bdd.integrations.strands import StrandsAdapter  # noqa: E402


# region tools
@tool
def lookup_order(order_id: str) -> str:
    """Look an order up."""
    return f"order {order_id} found"


@tool
def process_refund(order_id: str) -> str:
    """Refund an order."""
    return f"refund for {order_id} issued"


# endregion tools


@tool
def failing_tool(order_id: str) -> str:
    """Always fails."""
    raise ValueError("backend down")


def make_agent(*turns, tools=()) -> Agent:
    return Agent(model=StubModel(*turns), tools=list(tools), callback_handler=None)


def kinds(execution) -> list[str]:
    return [event["event"] for event in execution.trace]


def test_plain_answer():
    execution = StrandsAdapter(make_agent(text_turn("Hello"))).run("hi")
    assert execution.succeeded
    assert execution.output == "Hello"
    assert execution.tool_calls == []
    assert kinds(execution) == ["run_started", "message", "run_finished"]
    assert execution.metadata["usage"] == {
        "requests": 1,
        "input_tokens": 3,
        "output_tokens": 2,
        "total_tokens": 5,
    }


def test_latency_is_reported_as_duration():
    execution = StrandsAdapter(make_agent(text_turn("Hello"))).run("hi")
    assert execution.metadata["duration_s"] == pytest.approx(0.007)


def test_scenario_dict_input_is_sent_to_the_sdk_as_text():
    agent = make_agent(text_turn("ok"))
    StrandsAdapter(agent).run({"message": "where is my order?"})
    assert agent.messages[0]["content"] == [{"text": "where is my order?"}]


def test_tool_call_is_paired_with_its_result():
    agent = make_agent(
        tool_turn(("lookup_order", {"order_id": "ORD-1"}, "t1")),
        text_turn("found it"),
        tools=[lookup_order],
    )
    execution = StrandsAdapter(agent).run("status of ORD-1")
    assert execution.output == "found it"
    [call] = execution.tool_calls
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
    assert execution.metadata["usage"]["total_tokens"] == 10


def test_tool_error_sets_the_error_of_the_call():
    agent = make_agent(
        tool_turn(("failing_tool", {"order_id": "ORD-1"}, "t1")),
        text_turn("sorry"),
        tools=[failing_tool],
    )
    execution = StrandsAdapter(agent).run("go")
    assert execution.succeeded
    [call] = execution.tool_calls
    assert call.result is None
    assert "backend down" in call.error


def test_two_tools_are_recorded_in_order():
    agent = make_agent(
        tool_turn(
            ("lookup_order", {"order_id": "ORD-1"}, "t1"),
            ("process_refund", {"order_id": "ORD-1"}, "t2"),
        ),
        text_turn("done"),
        tools=[lookup_order, process_refund],
    )
    execution = StrandsAdapter(agent).run("refund ORD-1")
    assert execution.tool_names == ["lookup_order", "process_refund"]
    assert [c.result for c in execution.tool_calls] == [
        "order ORD-1 found",
        "refund for ORD-1 issued",
    ]


def test_an_agent_is_isolated_between_runs():
    agent = make_agent(
        tool_turn(("lookup_order", {"order_id": "ORD-1"}, "t1")),
        text_turn("first"),
        text_turn("second"),
        tools=[lookup_order],
    )
    adapter = StrandsAdapter(agent)
    first, second = adapter.run("one"), adapter.run("two")
    assert first.tool_names == ["lookup_order"]
    assert second.tool_calls == []
    assert second.output == "second"
    assert second.metadata["usage"]["total_tokens"] == 5


def test_a_factory_gives_a_fresh_agent_to_every_run():
    built = []

    def factory():
        built.append(make_agent(text_turn("hi")))
        return built[-1]

    adapter = StrandsAdapter(factory)
    adapter.run("one")
    adapter.run("two")
    assert len(built) == 2
    assert built[0] is not built[1]


def test_failure_is_reported_with_the_tool_calls_made_before_it():
    agent = make_agent(
        tool_turn(("lookup_order", {"order_id": "ORD-1"}, "t1")),
        tools=[lookup_order],
    )
    execution = StrandsAdapter(agent).run("go")
    assert execution.status == "failed"
    assert isinstance(execution.error, Exception)
    assert execution.tool_names == ["lookup_order"]


def test_a_failing_factory_is_reported_not_raised():
    def factory():
        raise RuntimeError("cannot build")

    execution = StrandsAdapter(factory).run("hi")
    assert execution.status == "failed"
    assert str(execution.error) == "cannot build"
    assert execution.metadata == {}


def test_load_adapter_finds_strands():
    assert load_adapter("strands") is StrandsAdapter


def test_missing_sdk_gives_an_actionable_error(monkeypatch):
    monkeypatch.setitem(sys.modules, "strands", None)
    monkeypatch.setattr("pytest_agent_bdd.integrations._dependencies.find_spec", lambda name: None)
    monkeypatch.delitem(sys.modules, "pytest_agent_bdd.integrations.strands", raising=False)
    with pytest.raises(MissingIntegrationError, match=r"pytest-agent-bdd\[strands\]"):
        importlib.import_module("pytest_agent_bdd.integrations.strands")
