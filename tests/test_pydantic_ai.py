"""PydanticAIAdapter with scripted models: offline, deterministic."""

import asyncio
import importlib
import sys
from decimal import Decimal

import pytest

pytest.importorskip("pydantic_ai")


from pydantic import BaseModel  # noqa: E402
from pydantic_ai import Agent, ModelResponse, ModelRetry, TextPart, ToolCallPart  # noqa: E402
from pydantic_ai.models.function import FunctionModel  # noqa: E402
from pydantic_ai.usage import RequestUsage, UsageLimits  # noqa: E402
from pydantic_ai_stub import scripted, text_turn, tool_turn  # noqa: E402

from pytest_agent_bdd.cassettes import execution_to_json_dict  # noqa: E402
from pytest_agent_bdd.integrations import (  # noqa: E402
    MissingIntegrationError,
    load_adapter,
)
from pytest_agent_bdd.integrations.pydantic_ai import PydanticAIAdapter  # noqa: E402


class Order(BaseModel):
    order_id: str
    status: str


def make_agent(*turns, tools=(), **kwargs) -> Agent:
    agent = Agent(scripted(*turns), **kwargs)
    for function in tools:
        agent.tool_plain(function)
    return agent


# region tools
def lookup_order(order_id: str) -> str:
    """Look an order up."""
    return f"order {order_id} found"


def process_refund(order_id: str) -> str:
    """Refund an order."""
    return f"refund for {order_id} issued"


# endregion tools


def failing_tool(order_id: str) -> str:
    """Ask the model to retry."""
    raise ModelRetry("order service busy")


def broken_tool(order_id: str) -> str:
    """Raise an exception."""
    raise ValueError("backend down")


def order_details(order_id: str) -> Order:
    """Return a structured result."""
    return Order(order_id=order_id, status="shipped")


def kinds(execution) -> list[str]:
    return [event["event"] for event in execution.trace]


def test_plain_answer():
    execution = PydanticAIAdapter(make_agent(text_turn("Hello"))).run("hi")
    assert execution.succeeded
    assert execution.output == "Hello"
    assert execution.tool_calls == []
    assert kinds(execution) == ["run_started", "message", "run_finished"]
    usage = execution.metadata["usage"]
    assert usage["requests"] == 1
    assert usage["total_tokens"] == usage["input_tokens"] + usage["output_tokens"] > 0


def test_scenario_dict_input_is_sent_to_the_model_as_text():
    seen = []

    def respond(messages, info):
        seen.append(messages[0].parts[-1].content)
        return text_turn("ok")

    PydanticAIAdapter(Agent(FunctionModel(respond))).run({"message": "where is my order?"})
    assert seen == ["where is my order?"]


def test_tool_call_is_paired_with_its_result():
    agent = make_agent(
        tool_turn(("lookup_order", {"order_id": "ORD-1"}, "t1")),
        text_turn("found it"),
        tools=[lookup_order],
    )
    execution = PydanticAIAdapter(agent).run("status of ORD-1")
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
    assert execution.metadata["usage"]["tool_calls"] == 1


def test_arguments_given_as_json_text_become_a_dict():
    agent = make_agent(
        tool_turn(("lookup_order", '{"order_id": "ORD-1"}', "t1")),
        text_turn("ok"),
        tools=[lookup_order],
    )
    [call] = PydanticAIAdapter(agent).run("go").tool_calls
    assert call.arguments == {"order_id": "ORD-1"}


def test_a_tool_asking_for_a_retry_sets_the_error_of_the_call():
    agent = make_agent(
        tool_turn(("failing_tool", {"order_id": "ORD-1"}, "t1")),
        text_turn("sorry"),
        tools=[failing_tool],
    )
    execution = PydanticAIAdapter(agent).run("go")
    assert execution.succeeded
    [call] = execution.tool_calls
    assert call.result is None
    assert "order service busy" in call.error


def test_two_tools_are_recorded_in_order():
    agent = make_agent(
        tool_turn(
            ("lookup_order", {"order_id": "ORD-1"}, "t1"),
            ("process_refund", {"order_id": "ORD-1"}, "t2"),
        ),
        text_turn("done"),
        tools=[lookup_order, process_refund],
    )
    execution = PydanticAIAdapter(agent).run("refund ORD-1")
    assert execution.tool_names == ["lookup_order", "process_refund"]
    assert [c.result for c in execution.tool_calls] == [
        "order ORD-1 found",
        "refund for ORD-1 issued",
    ]


def test_structured_output_is_json_and_its_tool_is_not_a_tool_call():
    agent = make_agent(
        tool_turn(("lookup_order", {"order_id": "ORD-1"}, "t1")),
        tool_turn(("final_result", {"order_id": "ORD-1", "status": "shipped"}, "t2")),
        tools=[lookup_order],
        output_type=Order,
    )
    execution = PydanticAIAdapter(agent).run("go")
    assert execution.succeeded
    assert execution.tool_names == ["lookup_order"]
    assert Order.model_validate_json(execution.output) == Order(order_id="ORD-1", status="shipped")


def test_a_tool_returning_a_model_is_recorded_as_json_that_a_cassette_accepts():
    agent = make_agent(
        tool_turn(("order_details", {"order_id": "ORD-1"}, "t1")),
        text_turn("shipped"),
        tools=[order_details],
    )
    execution = PydanticAIAdapter(agent).run("go")
    [call] = execution.tool_calls
    assert call.result == {"order_id": "ORD-1", "status": "shipped"}
    assert execution_to_json_dict(execution)["tool_calls"][0]["result"] == call.result


def test_an_agent_is_isolated_between_runs():
    agent = make_agent(
        tool_turn(("lookup_order", {"order_id": "ORD-1"}, "t1")),
        text_turn("first"),
        text_turn("second"),
        tools=[lookup_order],
    )
    adapter = PydanticAIAdapter(agent)
    first, second = adapter.run("one"), adapter.run("two")
    assert first.tool_names == ["lookup_order"]
    assert second.tool_calls == []
    assert second.output == "second"
    assert second.metadata["usage"]["requests"] == 1


def test_a_factory_gives_a_fresh_agent_to_every_run():
    built = []

    def factory():
        built.append(make_agent(text_turn("hi")))
        return built[-1]

    adapter = PydanticAIAdapter(factory)
    adapter.run("one")
    adapter.run("two")
    assert len(built) == 2
    assert built[0] is not built[1]


def test_a_factory_can_return_an_agent_and_its_dependencies():
    def respond(messages, info):
        return text_turn("ok")

    agent = Agent(FunctionModel(respond), deps_type=str)
    seen = []

    @agent.tool
    def whoami(ctx) -> str:  # pragma: no cover - not called
        return ctx.deps

    @agent.instructions
    def instructions(ctx) -> str:
        seen.append(ctx.deps)
        return "be brief"

    execution = PydanticAIAdapter(lambda: (agent, "ORD-DEPS")).run("hi")
    assert execution.succeeded
    assert seen == ["ORD-DEPS"]


def priced(part, cost):
    """A model response whose cost is known, as with a model that ``genai-prices`` knows."""
    usage = RequestUsage(input_tokens=10, output_tokens=5, cost=cost)
    return ModelResponse(parts=[part], usage=usage)


def test_the_cost_of_a_priced_run_is_summed_over_its_responses():
    agent = make_agent(
        priced(ToolCallPart("lookup_order", {"order_id": "ORD-1"}, "t1"), Decimal("0.002")),
        priced(TextPart("done"), Decimal("0.001")),
        tools=[lookup_order],
    )
    execution = PydanticAIAdapter(agent).run("go")
    assert execution.succeeded
    assert execution.metadata["cost_usd"] == pytest.approx(0.003)


def test_an_unpriced_run_reports_no_cost():
    execution = PydanticAIAdapter(make_agent(text_turn("done"))).run("go")
    assert execution.succeeded
    assert "usage" in execution.metadata
    assert "cost_usd" not in execution.metadata


def test_a_partly_priced_run_reports_no_cost():
    agent = make_agent(
        priced(ToolCallPart("lookup_order", {"order_id": "ORD-1"}, "t1"), Decimal("0.002")),
        priced(TextPart("done"), None),
        tools=[lookup_order],
    )
    execution = PydanticAIAdapter(agent).run("go")
    assert execution.succeeded
    assert "cost_usd" not in execution.metadata


def test_a_failed_run_reports_the_cost_of_the_responses_it_got():
    agent = make_agent(
        priced(ToolCallPart("lookup_order", {"order_id": "ORD-1"}, "t1"), Decimal("0.002")),
        priced(ToolCallPart("lookup_order", {"order_id": "ORD-2"}, "t2"), Decimal("0.001")),
        tools=[lookup_order],
    )
    execution = PydanticAIAdapter(agent, usage_limits=UsageLimits(request_limit=1)).run("go")
    assert execution.status == "failed"
    assert execution.metadata["cost_usd"] > 0


def test_failure_is_reported_with_the_tool_calls_made_before_it():
    agent = make_agent(
        tool_turn(("lookup_order", {"order_id": "ORD-1"}, "t1")),
        tool_turn(("lookup_order", {"order_id": "ORD-2"}, "t2")),
        tools=[lookup_order],
    )
    execution = PydanticAIAdapter(agent, usage_limits=UsageLimits(request_limit=1)).run("go")
    assert execution.status == "failed"
    assert isinstance(execution.error, Exception)
    assert execution.tool_names[0] == "lookup_order"
    assert execution.metadata["usage"]["requests"] >= 1


def test_an_exception_of_a_tool_is_a_failed_run_that_keeps_the_call():
    agent = make_agent(
        tool_turn(("broken_tool", {"order_id": "ORD-1"}, "t1")),
        tools=[broken_tool],
    )
    execution = PydanticAIAdapter(agent).run("go")
    assert execution.status == "failed"
    assert str(execution.error) == "backend down"
    assert execution.tool_names == ["broken_tool"]


def test_a_failing_factory_is_reported_not_raised():
    def factory():
        raise RuntimeError("cannot build")

    execution = PydanticAIAdapter(factory).run("hi")
    assert execution.status == "failed"
    assert str(execution.error) == "cannot build"
    assert execution.metadata == {}


def test_the_adapter_runs_inside_a_running_event_loop():
    async def main():
        return PydanticAIAdapter(make_agent(text_turn("Hello"))).run("hi")

    assert asyncio.run(main()).output == "Hello"


def test_load_adapter_finds_pydantic_ai():
    assert load_adapter("pydantic-ai") is PydanticAIAdapter


def test_missing_sdk_gives_an_actionable_error(monkeypatch):
    monkeypatch.setitem(sys.modules, "pydantic_ai", None)
    monkeypatch.setattr("pytest_agent_bdd.integrations._dependencies.find_spec", lambda name: None)
    monkeypatch.delitem(sys.modules, "pytest_agent_bdd.integrations.pydantic_ai", raising=False)
    with pytest.raises(MissingIntegrationError, match=r"pytest-agent-bdd\[pydantic-ai\]"):
        importlib.import_module("pytest_agent_bdd.integrations.pydantic_ai")
