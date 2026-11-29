"""The adapter contract: the only boundary between the plugin and an agent framework."""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import Any, Protocol, runtime_checkable

from .models import COMPLETED, FAILED, AgentExecution, ToolCall


@runtime_checkable
class AgentAdapter(Protocol):
    """Runs an agent and returns a normalized :class:`AgentExecution`.

    Implementations must not raise for agent-side failures: they report them
    through ``AgentExecution.status`` and ``AgentExecution.error`` so that an
    agent failure is never confused with a failed assertion.
    """

    def run(self, input: Any) -> AgentExecution:
        """Run the agent on ``input`` and return the normalized record of that run."""
        ...


class ToolRecorder:
    """Helper given to plain-Python agents so they can report tool usage."""

    def __init__(self) -> None:
        self.calls: list[ToolCall] = []
        self.trace: list[dict[str, Any]] = []
        self.metadata: dict[str, Any] = {}

    def call(self, name: str, func: Callable[..., Any], /, **arguments: Any) -> Any:
        """Invoke ``func(**arguments)`` and record it as tool ``name``."""
        try:
            result = func(**arguments)
        except Exception as exc:  # the agent decides how to handle tool errors
            self.calls.append(ToolCall(name, dict(arguments), None, f"{type(exc).__name__}: {exc}"))
            self.event("tool_error", tool=name, error=str(exc))
            raise
        self.calls.append(ToolCall(name, dict(arguments), result))
        self.event("tool_call", tool=name, arguments=arguments)
        return result

    def record(self, name: str, result: Any = None, **arguments: Any) -> None:
        """Record a tool call that was executed elsewhere."""
        self.calls.append(ToolCall(name, dict(arguments), result))
        self.event("tool_call", tool=name, arguments=arguments)

    def usage(
        self,
        *,
        input_tokens: int | None = None,
        output_tokens: int | None = None,
        total_tokens: int | None = None,
        cost_usd: float | None = None,
    ) -> None:
        """Report token usage and cost of the run, for the budget steps."""
        tokens = {
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": total_tokens,
        }
        reported = {key: value for key, value in tokens.items() if value is not None}
        if reported:
            self.metadata.setdefault("usage", {}).update(reported)
        if cost_usd is not None:
            self.metadata["cost_usd"] = cost_usd

    def event(self, kind: str, **data: Any) -> None:
        self.trace.append({"event": kind, "t": time.monotonic(), **data})


class CallableAdapter:
    """Adapter for custom Python agents.

    Wraps ``agent(input, tools: ToolRecorder) -> output``. If ``state`` is
    given, it is called after the run to capture the agent's final state.
    """

    def __init__(
        self,
        agent: Callable[[Any, ToolRecorder], Any],
        state: Callable[[], Any] | None = None,
    ) -> None:
        self._agent = agent
        self._state = state

    def run(self, input: Any) -> AgentExecution:
        recorder = ToolRecorder()
        initial_state = self._state() if self._state else None
        recorder.event("run_started")
        try:
            output = self._agent(input, recorder)
            status, error = COMPLETED, None
        except Exception as exc:
            output, status, error = None, FAILED, exc
        recorder.event("run_finished", status=status)
        return AgentExecution(
            input=input,
            output=output,
            tool_calls=recorder.calls,
            trace=recorder.trace,
            initial_state=initial_state,
            final_state=self._state() if self._state else None,
            status=status,
            error=error,
            metadata=dict(recorder.metadata),
        )


def as_adapter(obj: Any) -> AgentAdapter:
    """Accept either an adapter or a plain callable agent."""
    if isinstance(obj, AgentAdapter):
        return obj
    if callable(obj):
        return CallableAdapter(obj)
    raise TypeError(
        f"{type(obj).__name__} is neither an AgentAdapter (with run(input) -> AgentExecution) "
        "nor a callable agent(input, tools)."
    )
