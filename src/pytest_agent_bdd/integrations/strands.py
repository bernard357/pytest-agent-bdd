"""Strands Agents integration (first-party, installed with the ``strands`` extra).

The adapter calls a ``strands.Agent`` and normalizes the conversation messages the run added:
tool calls are the ``toolUse`` content blocks, paired with the ``toolResult`` blocks that share
their ``toolUseId``. It registers no hook, so nothing global is configured.

Pass either an agent or a factory returning one. With a factory, every run gets a fresh agent.
With an agent, its messages are cleared before every run so scenarios stay isolated.
A ``strands.Agent`` is itself callable, so it is told from a factory with ``isinstance``.

Limitation: only the messages of the conversation are read, so a tool's streamed intermediate
events and the model's reasoning are not part of the trace.
"""

from __future__ import annotations

import json
import time
from typing import Any

from ._dependencies import require_dependency

require_dependency("strands", "strands")

from strands import Agent  # noqa: E402

from ..models import COMPLETED, FAILED, AgentExecution, ToolCall  # noqa: E402


class StrandsAdapter:
    """Run a ``strands.Agent`` and normalize its result.

    ``agent`` is a ``strands.Agent`` or a callable without arguments that returns one.
    Extra keyword arguments are passed to the agent call.
    """

    def __init__(self, agent: Any, **call_kwargs: Any) -> None:
        self.agent = agent
        self.call_kwargs = call_kwargs

    def run(self, input: Any) -> AgentExecution:
        trace: list[dict[str, Any]] = [_event("run_started")]
        status, error = COMPLETED, None
        output: Any = None
        agent: Any = None
        before: tuple[dict[str, int], int, int] = ({}, 0, 0)
        try:
            agent = self._agent()
            before = _counters(agent)
            result = agent(_prompt(input), **self.call_kwargs)
            output = _text(result.message)
        except Exception as exc:
            status, error = FAILED, exc
        messages = list(getattr(agent, "messages", None) or [])
        tool_calls = _record_messages(messages, trace)
        trace.append(_event("run_finished", status=status))
        metadata: dict[str, Any] = {}
        if agent is not None:
            metadata = _metadata(agent, before)
        return AgentExecution(
            input=input,
            output=output,
            tool_calls=tool_calls,
            trace=trace,
            status=status,
            error=error,
            metadata=metadata,
        )

    def _agent(self) -> Any:
        if isinstance(self.agent, Agent):
            self.agent.messages.clear()
            return self.agent
        return self.agent()


def _prompt(input: Any) -> Any:
    """Scenario steps give a dict with a ``message``; the SDK takes a string or content."""
    if isinstance(input, dict):
        return input["message"] if "message" in input else json.dumps(input, default=str)
    return input


def _event(kind: str, **data: Any) -> dict[str, Any]:
    return {"event": kind, "t": time.monotonic(), **data}


def _text(message: Any) -> str:
    blocks = (message or {}).get("content", [])
    return "".join(block["text"] for block in blocks if "text" in block)


def _counters(agent: Any) -> tuple[dict[str, int], int, int]:
    """Metrics accumulate over the agent's life, so a run reports the difference."""
    metrics = agent.event_loop_metrics
    latency = metrics.accumulated_metrics.get("latencyMs", 0)
    return dict(metrics.accumulated_usage), metrics.cycle_count, latency


def _metadata(agent: Any, before: tuple[dict[str, int], int, int]) -> dict[str, Any]:
    usage_before, cycles_before, latency_before = before
    metrics = agent.event_loop_metrics
    now = metrics.accumulated_usage
    metadata: dict[str, Any] = {
        "usage": {
            "requests": metrics.cycle_count - cycles_before,
            "input_tokens": now.get("inputTokens", 0) - usage_before.get("inputTokens", 0),
            "output_tokens": now.get("outputTokens", 0) - usage_before.get("outputTokens", 0),
            "total_tokens": now.get("totalTokens", 0) - usage_before.get("totalTokens", 0),
        }
    }
    latency_ms = metrics.accumulated_metrics.get("latencyMs", 0) - latency_before
    if latency_ms > 0:
        metadata["duration_s"] = latency_ms / 1000
    return metadata


def _record_messages(messages: list[Any], trace: list[dict[str, Any]]) -> list[ToolCall]:
    """Build trace events and tool calls (paired with results by tool use id)."""
    calls: list[tuple[str | None, ToolCall]] = []
    results: dict[str, tuple[Any, bool]] = {}
    for message in messages:
        role = message.get("role")
        for block in message.get("content", []):
            if "toolUse" in block:
                use = block["toolUse"]
                arguments = use.get("input")
                call = ToolCall(
                    use.get("name", "unknown"),
                    arguments if isinstance(arguments, dict) else {"raw": arguments},
                )
                calls.append((use.get("toolUseId"), call))
                trace.append(_event("tool_call", tool=call.name, arguments=call.arguments))
            elif "toolResult" in block:
                found = block["toolResult"]
                failed = found.get("status") == "error"
                call_id = found.get("toolUseId")
                if call_id is not None:
                    results[call_id] = (_result_value(found.get("content", [])), failed)
                trace.append(_event("tool_output", call_id=call_id, error=failed))
            elif "text" in block and role == "assistant":
                trace.append(_event("message"))
    return [_pair(call, call_id, results) for call_id, call in calls]


def _result_value(content: list[Any]) -> Any:
    """A tool result holds text or json blocks: one text block gives a string."""
    values = [block["text"] if "text" in block else block.get("json") for block in content]
    return values[0] if len(values) == 1 else values


def _pair(call: ToolCall, call_id: str | None, results: dict[str, tuple[Any, bool]]) -> ToolCall:
    if call_id is None or call_id not in results:
        return call
    value, failed = results[call_id]
    if failed:
        return ToolCall(call.name, call.arguments, None, str(value))
    return ToolCall(call.name, call.arguments, value)
