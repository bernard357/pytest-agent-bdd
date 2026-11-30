"""Tests of the scripted model and of the graph, specific to the LangGraph implementation."""

from pathlib import Path

import pytest

pytest.importorskip("langgraph.graph")

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage  # noqa: E402
from langgraph_puppet import build_agent  # noqa: E402
from langgraph_puppet.brain import ScriptedChatModel  # noqa: E402
from puppet_world import load_world  # noqa: E402

PUPPET = Path(__file__).resolve().parents[3] / "fixtures" / "puppet"
REQUEST = "Order 3 ergonomic chairs for the Paris office"
ITEM = '[{"sku": "CH-100", "name": "Ergonomic chair", "price": 120, "stock": 10}]'


def _ask(*history) -> AIMessage:
    messages = [HumanMessage(REQUEST), *history]
    return ScriptedChatModel().invoke(messages)


def _turn(tool: str, content: str, call_id: str, status: str = "success") -> list:
    call = AIMessage("", tool_calls=[{"name": tool, "args": {}, "id": call_id}])
    return [call, ToolMessage(content, name=tool, tool_call_id=call_id, status=status)]


def _graph(world: str):
    return build_agent(load_world(PUPPET / "worlds" / f"{world}.json"), PUPPET / "skills")


def test_the_model_loads_the_skill_first():
    call = _ask().tool_calls[0]
    assert (call["name"], call["args"]) == ("load_skill", {"name": "purchase-request"})


def test_the_model_asks_for_a_clear_request():
    reply = ScriptedChatModel().invoke([HumanMessage("hello")])
    assert not reply.tool_calls
    assert "tell me what to order" in reply.content


def test_the_model_reads_tool_results_that_come_as_text():
    history = [
        *_turn("load_skill", "text", "1"),
        *_turn("search_catalog", ITEM, "2"),
        *_turn("check_budget", '{"remaining": 5000, "sufficient": true}', "3"),
    ]
    call = _ask(*history).tool_calls[0]
    assert call["name"] == "place_order"
    assert call["args"] == {"sku": "CH-100", "quantity": 3, "cost_center": "Paris"}


def test_the_model_reads_an_empty_search_result():
    history = [*_turn("load_skill", "text", "1"), *_turn("search_catalog", "[]", "2")]
    assert "found no" in _ask(*history).content


def test_the_model_stops_after_two_failed_orders():
    history = [
        *_turn("load_skill", "text", "1"),
        *_turn("search_catalog", ITEM, "2"),
        *_turn("check_budget", '{"remaining": 5000, "sufficient": true}', "3"),
    ]
    failure = lambda cid: _turn("place_order", "failed", cid, status="error")  # noqa: E731
    assert _ask(*history).tool_calls[0]["name"] == "place_order"
    assert _ask(*history, *failure("4")).tool_calls[0]["name"] == "place_order"
    last = _ask(*history, *failure("4"), *failure("5"))
    assert not last.tool_calls
    assert "try again later" in last.content


def test_the_graph_runs_the_happy_path_through_the_tools_node():
    result = _graph("happy").invoke({"messages": [("user", REQUEST)]})
    assert "PO-0001" in result["messages"][-1].content
    names = [m.name for m in result["messages"] if isinstance(m, ToolMessage)]
    assert names == ["load_skill", "search_catalog", "check_budget", "place_order"]


def test_the_graph_reports_a_supplier_fault_as_an_error_message():
    result = _graph("supplier-down").invoke({"messages": [("user", REQUEST)]})
    errors = [m for m in result["messages"] if getattr(m, "status", None) == "error"]
    assert len(errors) == 2
    assert "try again later" in result["messages"][-1].content


def test_the_graph_shows_its_nodes_in_the_stream():
    nodes = {
        node
        for chunk in _graph("happy").stream(
            {"messages": [("user", REQUEST)]}, stream_mode="updates"
        )
        for node in chunk
    }
    assert nodes == {"agent", "tools"}
