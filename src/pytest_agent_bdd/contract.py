"""Reusable contract test suite for agent adapters.

Subclass :class:`AdapterContract` in a test module and provide the four fixtures
``adapter``, ``succeeding_input``, ``failing_input`` and ``tool_calling_input``.
pytest then collects the checks below against your adapter. The checks cover only
what every framework can satisfy; framework-specific expectations stay in your own tests.
"""

from __future__ import annotations

from typing import Any

import pytest

from .adapters import AgentAdapter
from .models import COMPLETED, AgentExecution, ToolCall


def _violation(rule: str, detail: str, execution: AgentExecution | None = None) -> str:
    message = f"adapter contract violated: {rule}. {detail}"
    if isinstance(execution, AgentExecution):
        message += f"\n{execution.summary()}"
    return message


def _run(adapter: AgentAdapter, input: Any, rule: str) -> AgentExecution:
    """Run the adapter and fail with a named rule if it raises or returns a wrong type."""
    try:
        execution = adapter.run(input)
    except Exception as exc:
        raise AssertionError(
            _violation(
                rule,
                f"run() raised {type(exc).__name__}: {exc}. Agent failures must be reported "
                "through status and error, not raised.",
            )
        ) from exc
    if not isinstance(execution, AgentExecution):
        raise AssertionError(
            _violation(rule, f"run() returned {type(execution).__name__}, not AgentExecution.")
        )
    return execution


class AdapterContract:
    """Base class of the adapter contract suite. Override the four fixtures."""

    @pytest.fixture
    def adapter(self) -> AgentAdapter:
        """A fresh adapter instance, built for each test."""
        raise NotImplementedError("override the `adapter` fixture")

    @pytest.fixture
    def succeeding_input(self) -> Any:
        """An input for which the agent completes without error."""
        raise NotImplementedError("override the `succeeding_input` fixture")

    @pytest.fixture
    def failing_input(self) -> Any:
        """An input for which the agent fails (the agent code raises)."""
        raise NotImplementedError("override the `failing_input` fixture")

    @pytest.fixture
    def tool_calling_input(self) -> Any:
        """An input for which the agent calls at least one tool, the same way on each run."""
        raise NotImplementedError("override the `tool_calling_input` fixture")

    def test_run_returns_agent_execution(self, adapter, succeeding_input):
        execution = _run(adapter, succeeding_input, "return type")
        assert execution.succeeded, _violation(
            "success path", "the succeeding input did not succeed.", execution
        )

    def test_agent_failure_is_reported_not_raised(self, adapter, failing_input):
        execution = _run(adapter, failing_input, "agent failure is reported, not raised")
        assert execution.error is not None, _violation(
            "agent failure is reported, not raised",
            "the failing input produced no error.",
            execution,
        )

    def test_status_error_and_succeeded_are_consistent(
        self, adapter, succeeding_input, failing_input
    ):
        rule = "status, error and succeeded are consistent"
        ok = _run(adapter, succeeding_input, rule)
        assert ok.status == COMPLETED and ok.error is None and ok.succeeded, _violation(
            rule, "a successful run must have status 'completed', no error, succeeded True.", ok
        )
        failed = _run(adapter, failing_input, rule)
        assert failed.status != COMPLETED, _violation(
            rule, "a failed run must not have status 'completed'.", failed
        )
        assert failed.error is not None, _violation(
            rule, "a failed run must carry its error.", failed
        )
        assert not failed.succeeded, _violation(
            rule, "a failed run must have succeeded False.", failed
        )

    def test_tool_calls_are_recorded_in_order_with_arguments(self, adapter, tool_calling_input):
        rule = "tool calls are recorded in invocation order with arguments"
        execution = _run(adapter, tool_calling_input, rule)
        calls = execution.tool_calls
        assert calls, _violation(rule, "the tool-calling input recorded no tool call.", execution)
        for call in calls:
            assert isinstance(call, ToolCall), _violation(
                rule, f"tool_calls holds a {type(call).__name__}, not a ToolCall.", execution
            )
            assert isinstance(call.name, str) and call.name, _violation(
                rule, "every tool call needs a non-empty name.", execution
            )
            assert isinstance(call.arguments, dict), _violation(
                rule, f"arguments of '{call.name}' must be a dict.", execution
            )
        traced = [e for e in execution.trace if e.get("event") == "tool_call"]
        if traced:
            assert [e.get("tool") for e in traced] == execution.tool_names, _violation(
                rule, "tool_call trace events and tool_calls differ in order.", execution
            )

    def test_trace_entries_are_dicts_with_an_event_key(self, adapter, tool_calling_input):
        rule = "trace entries are dicts with an 'event' key"
        execution = _run(adapter, tool_calling_input, rule)
        assert isinstance(execution.trace, list), _violation(
            rule, "trace must be a list.", execution
        )
        for entry in execution.trace:
            assert isinstance(entry, dict) and "event" in entry, _violation(
                rule, f"invalid trace entry: {entry!r}.", execution
            )

    def test_nothing_leaks_between_runs(self, adapter, tool_calling_input):
        rule = "nothing leaks from one run to the next"
        first = _run(adapter, tool_calling_input, rule)
        second = _run(adapter, tool_calling_input, rule)
        assert second is not first, _violation(rule, "run() returned the same object twice.")
        assert second.tool_calls is not first.tool_calls, _violation(
            rule, "two runs share one tool_calls list.", second
        )
        assert second.tool_names == first.tool_names, _violation(
            rule,
            f"the second run recorded {second.tool_names}, the first {first.tool_names}.",
            second,
        )
        assert len(second.trace) == len(first.trace), _violation(
            rule,
            f"the second run has {len(second.trace)} trace entries, the first {len(first.trace)}.",
            second,
        )
