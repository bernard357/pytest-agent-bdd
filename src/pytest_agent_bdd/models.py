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
            lines.append(f"error: {type(self.error).__name__}: {self.error}")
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
