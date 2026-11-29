"""Deterministic LangGraph graphs for tests and examples. No model provider, no API key."""

from __future__ import annotations

from typing import Any

from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage
from langchain_core.tools import tool
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode


@tool
def lookup_order(order_id: str) -> str:
    """Look up an order."""
    return f"order {order_id}: 100 EUR"


@tool
def process_refund(order_id: str) -> str:
    """Refund an order."""
    return f"refunded {order_id}"


@tool
def broken_tool(order_id: str) -> str:
    """A tool that always fails."""
    raise RuntimeError("orders service is down")


def _call(name: str, call_id: str, **args: Any) -> AIMessage:
    return AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": call_id}])


def _agent_graph(tools: list[Any], script: list[AIMessage]) -> Any:
    model = GenericFakeChatModel(messages=iter(script))

    def agent(state: MessagesState) -> dict[str, Any]:
        return {"messages": [model.invoke(state["messages"])]}

    def route(state: MessagesState) -> str:
        return "tools" if getattr(state["messages"][-1], "tool_calls", None) else END

    graph = StateGraph(MessagesState)
    graph.add_node("agent", agent)
    graph.add_node("tools", ToolNode(tools, handle_tool_errors=True))
    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", route, ["tools", END])
    graph.add_edge("tools", "agent")
    return graph.compile()


def answer_graph() -> Any:
    """No tool call: the agent answers directly."""
    return _agent_graph([lookup_order], [AIMessage(content="Hello, how can I help?")])


def lookup_graph() -> Any:
    """One tool call that returns a result."""
    script = [_call("lookup_order", "c1", order_id="ORD-1"), AIMessage(content="Order found.")]
    return _agent_graph([lookup_order, process_refund], script)


def ordered_tools_graph() -> Any:
    """Two tool calls in sequence: lookup, then refund."""
    script = [
        _call("lookup_order", "c1", order_id="ORD-1"),
        _call("process_refund", "c2", order_id="ORD-1"),
        AIMessage(content="Refund done."),
    ]
    return _agent_graph([lookup_order, process_refund], script)


def tool_error_graph() -> Any:
    """One tool call that raises; the graph recovers and answers."""
    script = [_call("broken_tool", "c1", order_id="ORD-1"), AIMessage(content="Service down.")]
    return _agent_graph([broken_tool], script)


def node_exception_graph() -> Any:
    """A first node succeeds, a second node raises."""

    def first(state: MessagesState) -> dict[str, Any]:
        return {"messages": [AIMessage(content="step one")]}

    def second(state: MessagesState) -> dict[str, Any]:
        raise RuntimeError("model provider timeout")

    graph = StateGraph(MessagesState)
    graph.add_node("first", first)
    graph.add_node("second", second)
    graph.add_edge(START, "first")
    graph.add_edge("first", "second")
    graph.add_edge("second", END)
    return graph.compile()
