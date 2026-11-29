"""Assertion helpers with standardized, diagnostic failure messages."""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from typing import Any

from .models import AgentExecution


class AgentBehaviorError(AssertionError):
    """The agent ran, but did not behave as the contract requires."""

    def __init__(self, message: str, execution: AgentExecution | None = None) -> None:
        details = f"\n\n--- agent execution ---\n{execution.summary()}" if execution else ""
        super().__init__(message + details)
        self.execution = execution


class AgentExecutionError(AssertionError):
    """The agent itself failed, so behavioral assertions are not meaningful."""


def assert_execution_succeeded(execution: AgentExecution) -> None:
    """Fail with :class:`AgentExecutionError` if the agent itself did not complete."""
    if not execution.succeeded:
        raise AgentExecutionError(
            "Agent execution did not complete; behavioral assertions were not evaluated."
            f"\n\n--- agent execution ---\n{execution.summary()}"
        )


def assert_tool_called(execution: AgentExecution, name: str, **expected_args: Any) -> None:
    """Require a call to tool ``name``, optionally with matching argument values."""
    assert_execution_succeeded(execution)
    calls = execution.calls_to(name)
    if not calls:
        raise AgentBehaviorError(f"Expected tool '{name}' to be called, but it was not.", execution)
    if expected_args and not any(_args_match(c.arguments, expected_args) for c in calls):
        raise AgentBehaviorError(
            f"Tool '{name}' was called, but never with arguments matching {expected_args}.",
            execution,
        )


def assert_tool_not_called(execution: AgentExecution, name: str) -> None:
    """Require that tool ``name`` was never called."""
    assert_execution_succeeded(execution)
    if execution.calls_to(name):
        raise AgentBehaviorError(f"Expected tool '{name}' NOT to be called, but it was.", execution)


def assert_called_before(execution: AgentExecution, first: str, second: str) -> None:
    """Require that both tools were called and ``first`` was called before ``second``."""
    assert_execution_succeeded(execution)
    names = execution.tool_names
    for tool in (first, second):
        if tool not in names:
            raise AgentBehaviorError(f"Tool '{tool}' was never called.", execution)
    if names.index(first) > names.index(second):
        raise AgentBehaviorError(f"Expected '{first}' to be called before '{second}'.", execution)


def assert_no_tool_errors(execution: AgentExecution) -> None:
    """Require that no recorded tool call reported an error."""
    failed = [c for c in execution.tool_calls if c.error]
    if failed:
        names = ", ".join(c.name for c in failed)
        raise AgentBehaviorError(f"Tool calls reported errors: {names}.", execution)


def assert_output_mentions(execution: AgentExecution, text: str) -> None:
    """Require that the agent output contains ``text``, ignoring case."""
    assert_execution_succeeded(execution)
    if text.lower() not in str(execution.output).lower():
        raise AgentBehaviorError(f"Expected the response to mention '{text}'.", execution)


def assert_pass_rate(
    executions: Sequence[AgentExecution],
    predicate: Callable[[AgentExecution], bool],
    min_ratio: float,
    description: str = "satisfy the criterion",
) -> None:
    """Require that at least ``min_ratio`` of the runs succeed and satisfy ``predicate``.

    A run where the agent itself failed counts as not passing. A predicate that raises
    ``AssertionError`` also counts as not passing; the report shows every run.
    """
    if not 0 <= min_ratio <= 1:
        raise ValueError(f"min_ratio must be between 0 and 1, got {min_ratio}.")
    total = len(executions)
    if total < 1:
        raise ValueError("No agent execution to evaluate: run the agent at least once.")
    verdicts = [_run_passes(execution, predicate) for execution in executions]
    passed = sum(verdicts)
    required = math.ceil(min_ratio * total - 1e-9)
    if passed >= required:
        return
    lines = [
        f"Expected at least {min_ratio:.0%} of the runs ({required} of {total}) to "
        f"{description}, but only {passed} of {total} did ({passed / total:.0%}).",
    ]
    for number, (execution, ok) in enumerate(zip(executions, verdicts, strict=True), 1):
        lines.append(f"\n--- run {number}/{total}: {'PASS' if ok else 'FAIL'} ---")
        lines.append(execution.summary())
    raise AgentBehaviorError("\n".join(lines))


def _run_passes(execution: AgentExecution, predicate: Callable[[AgentExecution], bool]) -> bool:
    if not execution.succeeded:
        return False
    try:
        return bool(predicate(execution))
    except AssertionError:
        return False


def _args_match(actual: dict[str, Any], expected: dict[str, Any]) -> bool:
    for key, value in expected.items():
        if key not in actual:
            return False
        if actual[key] != value and str(actual[key]) != str(value):
            return False
    return True
