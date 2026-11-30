import pytest

pytest.importorskip("langgraph.graph")

import langgraph_graphs as graphs  # noqa: E402

from pytest_agent_bdd import assert_called_before, assert_tool_called  # noqa: E402
from pytest_agent_bdd.integrations.langgraph import LangGraphAdapter  # noqa: E402


def run(graph, text="hi"):
    return LangGraphAdapter(graph).run(text)


def test_success_without_tool_call():
    execution = run(graphs.answer_graph())
    assert execution.succeeded
    assert execution.output == "Hello, how can I help?"
    assert execution.tool_calls == []
    assert [e["node"] for e in execution.trace] == ["agent"]
    assert execution.final_state["messages"][-1].content == execution.output


def test_trace_has_one_event_per_node_update():
    execution = run(graphs.lookup_graph())
    assert [e["node"] for e in execution.trace] == ["agent", "tools", "agent"]
    assert all(e["event"] == "node_update" for e in execution.trace)
    times = [e["t"] for e in execution.trace]
    assert times == sorted(times)


def test_tool_call_is_paired_with_its_result():
    execution = run(graphs.lookup_graph())
    assert execution.succeeded
    (call,) = execution.tool_calls
    assert call.name == "lookup_order"
    assert call.arguments == {"order_id": "ORD-1"}
    assert call.result == "order ORD-1: 100 EUR"
    assert call.error is None


def test_tool_error_is_reported_on_the_tool_call():
    execution = run(graphs.tool_error_graph())
    assert execution.succeeded
    (call,) = execution.tool_calls
    assert call.name == "broken_tool"
    assert "orders service is down" in call.error


def test_node_exception_keeps_partial_trace_and_does_not_raise():
    execution = run(graphs.node_exception_graph())
    assert execution.status == "failed"
    assert isinstance(execution.error, RuntimeError)
    assert [e["node"] for e in execution.trace] == ["first"]


def test_two_tools_keep_their_order():
    execution = run(graphs.ordered_tools_graph())
    assert execution.tool_names == ["lookup_order", "process_refund"]
    assert_called_before(execution, "lookup_order", "process_refund")
    assert_tool_called(execution, "process_refund", order_id="ORD-1")
    assert execution.calls_to("process_refund")[0].result == "refunded ORD-1"
