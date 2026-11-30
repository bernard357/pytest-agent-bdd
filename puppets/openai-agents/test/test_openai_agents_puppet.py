"""Tests of the scripted brain, the tool faults and the tracing, specific to this puppet."""

import json
from pathlib import Path

import pytest

pytest.importorskip("agents")

from agents.tracing import get_trace_provider  # noqa: E402
from openai_agents_puppet import build_agent, load_world  # noqa: E402
from openai_agents_puppet.brain import ScriptedModel  # noqa: E402

from pytest_agent_bdd.integrations.openai_agents import OpenAIAgentsAdapter  # noqa: E402

PUPPET = Path(__file__).resolve().parents[3] / "fixtures" / "puppet"
REQUEST = "Order 3 ergonomic chairs for the Paris office"


def _agent(world_name: str):
    world = load_world(PUPPET / "worlds" / f"{world_name}.json")
    return build_agent(world, PUPPET / "skills")


def _brain(items):
    model = ScriptedModel()
    import asyncio

    response = asyncio.run(model.get_response(None, items, None, [], None, [], None))
    return response.output[0]


def test_the_brain_loads_the_skill_first():
    call = _brain(REQUEST)
    assert (call.name, json.loads(call.arguments)) == ("load_skill", {"name": "purchase-request"})


def test_the_brain_asks_for_a_clear_request():
    assert _brain("hello").type == "message"


def test_the_brain_numbers_its_calls_from_the_history():
    items = [
        {"role": "user", "content": REQUEST},
        {"type": "function_call", "call_id": "call-1", "name": "load_skill", "arguments": "{}"},
        {"type": "function_call_output", "call_id": "call-1", "output": json.dumps("text")},
    ]
    call = _brain(items)
    assert (call.call_id, call.name) == ("call-2", "search_catalog")


def test_an_empty_search_reaches_the_model_as_an_empty_list():
    execution = OpenAIAgentsAdapter(_agent("unknown-item")).run({"message": REQUEST})
    search = next(call for call in execution.tool_calls if call.name == "search_catalog")
    assert search.result == "[]"


def test_a_supplier_fault_is_reported_as_a_tool_error_by_the_adapter():
    execution = OpenAIAgentsAdapter(_agent("supplier-down")).run({"message": REQUEST})
    orders = [call for call in execution.tool_calls if call.name == "place_order"]
    assert len(orders) == 2
    assert all(call.error for call in orders)
    assert execution.status == "completed"


def test_the_usage_of_the_run_is_reported():
    execution = OpenAIAgentsAdapter(_agent("happy")).run({"message": REQUEST})
    assert execution.metadata["usage"]["requests"] == len(execution.tool_calls) + 1


def test_tracing_is_disabled_by_the_factory():
    _agent("happy")
    assert get_trace_provider()._disabled is True
