"""Framework-independent data model for agent executions and judgments."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any

COMPLETED = "completed"
FAILED = "failed"


@dataclass(frozen=True)
class ToolCall:
    """One tool invocation observed during an agent execution."""

    name: str
    arguments: dict[str, Any] = field(default_factory=dict)
    result: Any = None
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        """Plain-dict form of the call, ready for JSON."""
        return {
            "name": self.name,
            "arguments": self.arguments,
            "result": self.result,
            "error": self.error,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ToolCall:
        return cls(
            name=data["name"],
            arguments=dict(data.get("arguments") or {}),
            result=data.get("result"),
            error=data.get("error"),
        )


class ReplayedAgentError(Exception):
    """Stands in for the exception of a recorded failed run.

    The original exception cannot be stored in a cassette, so only its type name and message
    are kept. ``summary()`` shows the original type name.
    """

    def __init__(self, type_name: str, message: str) -> None:
        super().__init__(message)
        self.type_name = type_name
        self.message = message


@dataclass
class AgentExecution:
    """Normalized record of a single agent run.

    Adapters translate framework-specific results into this structure so that
    the same Gherkin scenario can run against any agent framework.

    ``metadata`` conventions read by the budget steps:

    - ``duration_s``: wall-clock seconds of the run. ``AgentSession.run()`` sets it when
      the adapter has not.
    - ``usage``: a dict with ``input_tokens``, ``output_tokens`` and ``total_tokens``.
      When ``total_tokens`` is absent, the sum of input and output tokens is used.
    - ``cost_usd``: cost of the run in US dollars.

    Adapters report ``usage`` and ``cost_usd`` only when the framework provides them.
    A budget step fails when the data is missing, rather than passing silently.
    """

    input: Any
    output: Any = None
    tool_calls: list[ToolCall] = field(default_factory=list)
    trace: list[dict[str, Any]] = field(default_factory=list)
    initial_state: Any = None
    final_state: Any = None
    status: str = COMPLETED
    error: BaseException | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Plain-dict form of the run, ready for JSON.

        The error is stored as its type name and message. Values are not converted: the caller
        decides what to do with those that are not JSON.
        """
        return {
            "input": self.input,
            "output": self.output,
            "tool_calls": [call.to_dict() for call in self.tool_calls],
            "trace": self.trace,
            "initial_state": self.initial_state,
            "final_state": self.final_state,
            "status": self.status,
            "error": (
                None
                if self.error is None
                else {
                    "type": getattr(self.error, "type_name", type(self.error).__name__),
                    "message": str(self.error),
                }
            ),
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> AgentExecution:
        """Rebuild a run from :meth:`to_dict`; an error becomes a ``ReplayedAgentError``."""
        error = data.get("error")
        return cls(
            input=data.get("input"),
            output=data.get("output"),
            tool_calls=[ToolCall.from_dict(call) for call in data.get("tool_calls") or []],
            trace=list(data.get("trace") or []),
            initial_state=data.get("initial_state"),
            final_state=data.get("final_state"),
            status=data.get("status", COMPLETED),
            error=None if error is None else ReplayedAgentError(error["type"], error["message"]),
            metadata=dict(data.get("metadata") or {}),
        )

    @property
    def succeeded(self) -> bool:
        """True when the run completed and recorded no error."""
        return self.status == COMPLETED and self.error is None

    @property
    def tool_names(self) -> list[str]:
        """Names of the tools called, in invocation order."""
        return [call.name for call in self.tool_calls]

    def calls_to(self, name: str) -> list[ToolCall]:
        """Every call to the tool ``name``, in invocation order."""
        return [call for call in self.tool_calls if call.name == name]

    def summary(self, max_trace: int = 10) -> str:
        """Human-readable diagnostic used in assertion failure messages."""
        lines = [
            f"status: {self.status}",
            f"input: {_short(self.input)}",
            f"output: {_short(self.output)}",
        ]
        if self.error is not None:
            error_type = getattr(self.error, "type_name", type(self.error).__name__)
            lines.append(f"error: {error_type}: {self.error}")
        if self.tool_calls:
            lines.append("tool calls:")
            for i, call in enumerate(self.tool_calls, 1):
                suffix = f" -> ERROR {call.error}" if call.error else ""
                lines.append(f"  {i}. {call.name}({_short(call.arguments)}){suffix}")
        else:
            lines.append("tool calls: (none)")
        if self.trace:
            lines.append(f"trace (first {min(max_trace, len(self.trace))} of {len(self.trace)}):")
            lines.extend(f"  - {_short(event)}" for event in self.trace[:max_trace])
        return "\n".join(lines)


@dataclass
class Judgment:
    """Normalized result returned by every judge, whatever its implementation."""

    passed: bool
    score: float
    reason: str
    confidence: float | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


def _short(value: Any, limit: int = 200) -> str:
    try:
        text = value if isinstance(value, str) else json.dumps(value, default=str)
    except (TypeError, ValueError):
        text = repr(value)
    return text if len(text) <= limit else text[: limit - 3] + "..."
