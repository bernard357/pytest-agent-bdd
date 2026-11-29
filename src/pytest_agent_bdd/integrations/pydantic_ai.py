"""Pydantic AI integration (first-party, installed with the ``pydantic-ai`` extra).

The adapter runs a ``pydantic_ai.Agent`` with ``run_sync`` and normalizes the messages the run
added: tool calls are the ``ToolCallPart`` parts, paired with the ``ToolReturnPart`` parts that
share their ``tool_call_id``. It registers no hook, so nothing global is configured.

Pass an agent, or a factory returning an agent, or returning an ``(agent, deps)`` tuple for an
agent that needs dependencies. An agent keeps no conversation between runs, so nothing is reset.
A factory gives a fresh agent to every run.

Every value is made JSON-safe, so that a run can be recorded in a cassette.

Limitation: the tool calls that produce a structured output are not tool calls of the agent. They
are left out by reading the output tool names of the agent, which Pydantic AI does not expose
publicly. If that lookup fails, they appear as tool calls.
"""

from __future__ import annotations

import asyncio
import json
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Any

from ._dependencies import require_dependency

require_dependency("pydantic_ai", "pydantic-ai")

from pydantic import BaseModel  # noqa: E402
from pydantic_ai import capture_run_messages  # noqa: E402
from pydantic_ai.agent import AbstractAgent  # noqa: E402
from pydantic_core import to_jsonable_python  # noqa: E402

from ..models import COMPLETED, FAILED, AgentExecution, ToolCall  # noqa: E402

# The outcomes Pydantic AI maps to the error channel of a provider (``ERROR_OUTCOMES``).
_ERROR_OUTCOMES = frozenset({"failed", "retried"})


class PydanticAIAdapter:
    """Run a ``pydantic_ai.Agent`` and normalize its result.

    ``agent`` is an agent, or a callable without arguments that returns an agent or an
    ``(agent, deps)`` tuple. Extra keyword arguments (for example ``usage_limits``) are passed to
    ``Agent.run_sync``.
    """

    def __init__(self, agent: Any, **run_kwargs: Any) -> None:
        self.agent = agent
        self.run_kwargs = run_kwargs

    def run(self, input: Any) -> AgentExecution:
        trace: list[dict[str, Any]] = [_event("run_started")]
        status, error = COMPLETED, None
        output: Any = None
        messages: list[Any] = []
        usage: Any = None
        agent: Any = None
        try:
            agent, deps = self._agent()
            result, captured, failure = _call(agent, _prompt(input), deps, self.run_kwargs)
            if failure is not None:
                status, error, messages = FAILED, failure, captured
            else:
                messages = list(result.new_messages())
                output = _output(result.output)
                usage = _usage_of(result)
        except Exception as exc:
            status, error = FAILED, exc
        tool_calls = _record_messages(messages, trace, _output_tool_names(agent))
        trace.append(_event("run_finished", status=status))
        metadata: dict[str, Any] = {}
        if agent is not None:
            metadata["usage"] = _usage_dict(usage, messages)
            cost = _cost_usd(messages)
            if cost is not None:
                metadata["cost_usd"] = cost
        return AgentExecution(
            input=input,
            output=output,
            tool_calls=tool_calls,
            trace=trace,
            status=status,
            error=error,
            metadata=metadata,
        )

    def _agent(self) -> tuple[Any, Any]:
        target = self.agent
        if not isinstance(target, AbstractAgent):
            target = target()
        if isinstance(target, tuple):
            agent, deps = target
            return agent, deps
        return target, None


def _call(
    agent: Any, prompt: Any, deps: Any, run_kwargs: dict[str, Any]
) -> tuple[Any, list[Any], BaseException | None]:
    """Run the agent; messages of a failed run come from ``capture_run_messages``."""

    def attempt() -> tuple[Any, list[Any], BaseException | None]:
        with capture_run_messages() as captured:
            try:
                return agent.run_sync(prompt, deps=deps, **run_kwargs), [], None
            except Exception as exc:
                return None, list(captured), exc

    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return attempt()
    # ``run_sync`` cannot start inside a running event loop (for example an anyio test).
    with ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(attempt).result()


def _prompt(input: Any) -> Any:
    """Scenario steps give a dict with a ``message``; the SDK takes a string or content."""
    if isinstance(input, dict):
        return input["message"] if "message" in input else json.dumps(input, default=str)
    return input


def _event(kind: str, **data: Any) -> dict[str, Any]:
    return {"event": kind, "t": time.monotonic(), **data}


def _output(value: Any) -> Any:
    """Text stays text; a structured output becomes its JSON text."""
    if isinstance(value, str) or value is None:
        return value
    if isinstance(value, BaseModel):
        return value.model_dump_json()
    return json.dumps(to_jsonable_python(value, fallback=str))


def _jsonable(value: Any) -> Any:
    return to_jsonable_python(value, fallback=str)


def _output_tool_names(agent: Any) -> frozenset[str]:
    """Names of the tools that deliver a structured output (not exposed publicly)."""
    try:
        toolset = getattr(agent, "_output_toolset", None)
        return (
            frozenset(tool_def.name for tool_def in toolset.tool_defs) if toolset else frozenset()
        )
    except Exception:
        return frozenset()


def _record_messages(
    messages: list[Any], trace: list[dict[str, Any]], skipped: frozenset[str]
) -> list[ToolCall]:
    """Build trace events and tool calls (paired with results by tool call id)."""
    calls: list[tuple[str | None, ToolCall]] = []
    results: dict[str, tuple[Any, bool]] = {}
    for message in messages:
        for part in message.parts:
            kind = part.part_kind
            if kind == "tool-call" and part.tool_name not in skipped:
                call = ToolCall(part.tool_name, _jsonable(part.args_as_dict()))
                calls.append((part.tool_call_id, call))
                trace.append(_event("tool_call", tool=call.name, arguments=call.arguments))
            elif kind == "tool-return" and part.tool_name not in skipped:
                failed = getattr(part, "outcome", "success") in _ERROR_OUTCOMES
                results[part.tool_call_id] = (_jsonable(part.content), failed)
                trace.append(_event("tool_output", call_id=part.tool_call_id, error=failed))
            elif kind == "text":
                trace.append(_event("message", model=getattr(message, "model_name", None)))
    return [_pair(call, call_id, results) for call_id, call in calls]


def _pair(call: ToolCall, call_id: str | None, results: dict[str, tuple[Any, bool]]) -> ToolCall:
    if call_id is None or call_id not in results:
        return call
    value, failed = results[call_id]
    if failed:
        return ToolCall(
            call.name, call.arguments, None, value if isinstance(value, str) else json.dumps(value)
        )
    return ToolCall(call.name, call.arguments, value)


def _usage_of(result: Any) -> Any:
    """``usage`` is a property in recent releases and a method in older ones."""
    usage = result.usage
    return usage if hasattr(usage, "input_tokens") else usage()


def _cost_usd(messages: list[Any]) -> float | None:
    """Cost of the run in USD, or ``None`` when any response could not be priced.

    Pydantic AI prices each response with ``genai-prices`` and leaves ``cost`` at ``None`` for a
    model it does not know. A partial sum would pass a budget that the run may exceed, so nothing
    is reported unless every response is priced. ``cost`` is read with ``getattr`` because
    releases that predate the field do not have it.
    """
    costs = [getattr(m.usage, "cost", None) for m in messages if m.kind == "response"]
    if not costs or any(cost is None for cost in costs):
        return None
    return float(sum(costs))


def _usage_dict(usage: Any, messages: list[Any]) -> dict[str, int]:
    """Usage of a finished run, or the sum over the responses of a failed one."""
    if usage is not None:
        input_tokens, output_tokens = usage.input_tokens, usage.output_tokens
        requests, tool_calls = usage.requests, usage.tool_calls
    else:
        responses = [m for m in messages if m.kind == "response"]
        input_tokens = sum(r.usage.input_tokens for r in responses)
        output_tokens = sum(r.usage.output_tokens for r in responses)
        requests = len(responses)
        tool_calls = sum(1 for r in responses for p in r.parts if p.part_kind == "tool-call")
    return {
        "requests": requests,
        "tool_calls": tool_calls,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "total_tokens": input_tokens + output_tokens,
    }
