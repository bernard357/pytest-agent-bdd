"""Assertion helpers with standardized, diagnostic failure messages."""

from __future__ import annotations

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
    if not execution.succeeded:
        raise AgentExecutionError(
            "Agent execution did not complete; behavioral assertions were not evaluated."
            f"\n\n--- agent execution ---\n{execution.summary()}"
        )


def assert_tool_called(execution: AgentExecution, name: str, **expected_args: Any) -> None:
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
    assert_execution_succeeded(execution)
    if execution.calls_to(name):
        raise AgentBehaviorError(f"Expected tool '{name}' NOT to be called, but it was.", execution)


def assert_called_before(execution: AgentExecution, first: str, second: str) -> None:
    assert_execution_succeeded(execution)
    names = execution.tool_names
    for tool in (first, second):
        if tool not in names:
            raise AgentBehaviorError(f"Tool '{tool}' was never called.", execution)
    if names.index(first) > names.index(second):
        raise AgentBehaviorError(f"Expected '{first}' to be called before '{second}'.", execution)


def assert_no_tool_errors(execution: AgentExecution) -> None:
    failed = [c for c in execution.tool_calls if c.error]
    if failed:
        names = ", ".join(c.name for c in failed)
        raise AgentBehaviorError(f"Tool calls reported errors: {names}.", execution)


def assert_output_mentions(execution: AgentExecution, text: str) -> None:
    assert_execution_succeeded(execution)
    if text.lower() not in str(execution.output).lower():
        raise AgentBehaviorError(f"Expected the response to mention '{text}'.", execution)


def _args_match(actual: dict[str, Any], expected: dict[str, Any]) -> bool:
    for key, value in expected.items():
        if key not in actual:
            return False
        if actual[key] != value and str(actual[key]) != str(value):
            return False
    return True
