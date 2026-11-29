"""OpenAI Agents SDK integration (first-party, installed with the ``openai-agents`` extra).

The adapter runs an ``agents.Agent`` with ``Runner.run_sync`` and normalizes the result from
``RunResult.new_items``, so it needs no tracing processor and nothing global is configured.

Limitation: the SDK turns a tool exception into a message for the model. A tool error is
reported through ``ToolCall.error`` only when that message is the SDK's default one; a custom
``failure_error_function`` hides the error from the adapter.
"""

from __future__ import annotations

import json
import time
from typing import Any

from ._dependencies import require_dependency

require_dependency("agents", "openai-agents")

from agents import Runner  # noqa: E402
from agents.exceptions import AgentsException  # noqa: E402
from agents.tool import default_tool_error_function  # noqa: E402

from ..models import COMPLETED, FAILED, AgentExecution, ToolCall  # noqa: E402

_DEFAULT_TOOL_ERROR = default_tool_error_function(None, Exception())  # type: ignore[arg-type]


class OpenAIAgentsAdapter:
    """Run an ``agents.Agent`` and normalize its result.

    Extra keyword arguments (for example ``max_turns``) are passed to ``Runner.run_sync``.
    """

    def __init__(self, agent: Any, **run_kwargs: Any) -> None:
        self.agent = agent
        self.run_kwargs = run_kwargs

    def run(self, input: Any) -> AgentExecution:
        trace: list[dict[str, Any]] = [_event("run_started")]
        items: list[Any] = []
        usage: Any = None
        output: Any = None
        status, error = COMPLETED, None
        try:
            result = Runner.run_sync(self.agent, _sdk_input(input), **self.run_kwargs)
            items, usage, output = list(result.new_items), _usage(result), result.final_output
        except Exception as exc:
            status, error = FAILED, exc
            details = exc.run_data if isinstance(exc, AgentsException) else None
            if details is not None:
                items = list(details.new_items)
                usage = details.context_wrapper.usage
        tool_calls = _record_items(items, trace)
        trace.append(_event("run_finished", status=status))
        return AgentExecution(
            input=input,
            output=output,
            tool_calls=tool_calls,
            trace=trace,
            status=status,
            error=error,
            metadata={"usage": _usage_dict(usage)} if usage is not None else {},
        )


def _sdk_input(input: Any) -> Any:
    """Scenario steps give a dict with a ``message``; the SDK takes a string or input items."""
    if isinstance(input, dict):
        return input["message"] if "message" in input else json.dumps(input, default=str)
    return input


def _event(kind: str, **data: Any) -> dict[str, Any]:
    return {"event": kind, "t": time.monotonic(), **data}


def _usage(result: Any) -> Any:
    return result.context_wrapper.usage


def _usage_dict(usage: Any) -> dict[str, int]:
    return {
        name: getattr(usage, name)
        for name in ("requests", "input_tokens", "output_tokens", "total_tokens")
    }


def _get(raw: Any, name: str, default: Any = None) -> Any:
    if isinstance(raw, dict):
        return raw.get(name, default)
    return getattr(raw, name, default)


def _arguments(raw_arguments: Any) -> dict[str, Any]:
    if isinstance(raw_arguments, dict):
        return raw_arguments
    try:
        parsed = json.loads(raw_arguments or "{}")
    except (TypeError, ValueError):
        return {"raw": raw_arguments}
    return parsed if isinstance(parsed, dict) else {"raw": parsed}


def _record_items(items: list[Any], trace: list[dict[str, Any]]) -> list[ToolCall]:
    """Build trace events and tool calls (paired with outputs by call id) from run items."""
    calls: list[tuple[str | None, ToolCall]] = []
    outputs: dict[str, tuple[Any, bool]] = {}
    for item in items:
        kind = getattr(item, "type", type(item).__name__)
        raw = getattr(item, "raw_item", None)
        if kind == "tool_call_item":
            call = ToolCall(_get(raw, "name", "unknown"), _arguments(_get(raw, "arguments")))
            calls.append((_get(raw, "call_id"), call))
            trace.append(_event("tool_call", tool=call.name, arguments=call.arguments))
        elif kind == "tool_call_output_item":
            call_id, result = _get(raw, "call_id"), getattr(item, "output", None)
            failed = result == _DEFAULT_TOOL_ERROR
            if call_id is not None:
                outputs[call_id] = (result, failed)
            trace.append(_event("tool_output", call_id=call_id, error=failed))
        elif kind == "handoff_output_item":
            source, target = (
                getattr(item, "source_agent", None),
                getattr(item, "target_agent", None),
            )
            trace.append(
                _event(
                    "handoff",
                    source=getattr(source, "name", None),
                    target=getattr(target, "name", None),
                )
            )
        elif kind == "message_output_item":
            trace.append(_event("message", agent=getattr(item.agent, "name", None)))
        elif kind != "handoff_call_item":
            trace.append(_event(str(kind)))
    return [_pair(call, call_id, outputs) for call_id, call in calls]


def _pair(call: ToolCall, call_id: str | None, outputs: dict[str, tuple[Any, bool]]) -> ToolCall:
    if call_id is None or call_id not in outputs:
        return call
    result, failed = outputs[call_id]
    if failed:
        return ToolCall(call.name, call.arguments, None, str(result))
    return ToolCall(call.name, call.arguments, result)
