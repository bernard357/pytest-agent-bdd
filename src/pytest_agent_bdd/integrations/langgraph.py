"""LangGraph integration (first-party, installed with the ``langgraph`` extra).

Status: skeleton. Tool-call extraction from LangGraph message state is a
first implementation; trace capture via callbacks/streaming is still TODO.
"""

from __future__ import annotations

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
        try:
            # TODO: use graph.stream(..., stream_mode="updates") to capture node-level trace.
            state = self.graph.invoke(payload)
            status, error = COMPLETED, None
        except Exception as exc:
            state, status, error = None, FAILED, exc
        return AgentExecution(
            input=input,
            output=_final_text(state),
            tool_calls=_tool_calls(state),
            trace=trace,
            final_state=state,
            status=status,
            error=error,
        )


def _messages(state: Any) -> list[Any]:
    if isinstance(state, dict):
        return list(state.get("messages", []))
    return []


def _final_text(state: Any) -> Any:
    messages = _messages(state)
    if not messages:
        return state
    return getattr(messages[-1], "content", messages[-1])


def _tool_calls(state: Any) -> list[ToolCall]:
    calls = []
    for message in _messages(state):
        for call in getattr(message, "tool_calls", None) or []:
            calls.append(ToolCall(name=call.get("name", "?"), arguments=call.get("args", {})))
    return calls
