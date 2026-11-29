"""LangGraph integration (first-party, installed with the ``langgraph`` extra).

The adapter runs a compiled graph with ``stream(stream_mode=["updates", "values"])``.
Each chunk is a ``(mode, payload)`` tuple:

- ``"updates"``: ``{node_name: update}``, one per node step. The adapter records one
  ``node_update`` trace event for each. ``update`` is a dict (or ``None`` for a node that
  returns nothing) and may hold new ``messages``.
- ``"values"``: the full state after each step. The last one is the final state, so no
  checkpointer is needed.

A ``ToolMessage`` carries ``tool_call_id`` and ``status`` (``"success"`` or ``"error"``).
Tool calls are read from ``AIMessage.tool_calls`` and paired with their ``ToolMessage``
by ``tool_call_id``. An exception raised while streaming is reported through
``status="failed"`` and ``error``; the trace collected before it is kept.
"""

from __future__ import annotations

import time
from typing import Any

from ._dependencies import require_dependency

require_dependency("langgraph", "langgraph")

from ..models import COMPLETED, FAILED, AgentExecution, ToolCall  # noqa: E402


class LangGraphAdapter:
    """Run a compiled LangGraph graph and normalize its result."""

    def __init__(self, graph: Any, input_key: str = "messages") -> None:
        self.graph = graph
        self.input_key = input_key

    def run(self, input: Any) -> AgentExecution:
        payload = input if isinstance(input, dict) else {self.input_key: [("user", str(input))]}
        trace: list[dict[str, Any]] = []
        messages: list[Any] = []
        state: Any = None
        status, error = COMPLETED, None
        try:
            for mode, chunk in self.graph.stream(payload, stream_mode=["updates", "values"]):
                if mode == "values":
                    state = chunk
                elif mode == "updates":
                    _record_updates(chunk, trace, messages)
        except Exception as exc:
            status, error = FAILED, exc
        if state is not None:
            messages = _messages(state)
        return AgentExecution(
            input=input,
            output=_final_text(state, messages),
            tool_calls=_tool_calls(messages),
            trace=trace,
            final_state=state,
            status=status,
            error=error,
        )


def _record_updates(chunk: Any, trace: list[dict[str, Any]], messages: list[Any]) -> None:
    for node, update in (chunk or {}).items():
        new_messages = _messages(update)
        messages.extend(new_messages)
        trace.append(
            {
                "event": "node_update",
                "node": node,
                "t": time.monotonic(),
                "messages": len(new_messages),
            }
        )


def _messages(state: Any) -> list[Any]:
    if isinstance(state, dict):
        value = state.get("messages", [])
        return list(value) if isinstance(value, (list, tuple)) else [value]
    return []


def _final_text(state: Any, messages: list[Any]) -> Any:
    if not messages:
        return state
    return getattr(messages[-1], "content", messages[-1])


def _tool_calls(messages: list[Any]) -> list[ToolCall]:
    results = {
        message.tool_call_id: message
        for message in messages
        if getattr(message, "tool_call_id", None) is not None
    }
    calls = []
    for message in messages:
        for call in getattr(message, "tool_calls", None) or []:
            reply = results.get(call.get("id"))
            failed = reply is not None and getattr(reply, "status", None) == "error"
            content = None if reply is None else reply.content
            calls.append(
                ToolCall(
                    name=call.get("name", "?"),
                    arguments=call.get("args", {}),
                    result=None if failed else content,
                    error=str(content) if failed else None,
                )
            )
    return calls
