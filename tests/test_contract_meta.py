"""The contract catches adapters that break the protocol."""

import pytest

from pytest_agent_bdd import AdapterContract, AgentExecution, ToolCall

CONTRACT = AdapterContract()


class RaisingAdapter:
    def run(self, input):
        raise RuntimeError("boom")


class DictAdapter:
    def run(self, input):
        return {"output": "ok"}


class LeakyAdapter:
    """Keeps tool calls from earlier runs."""

    def __init__(self):
        self._calls = []

    def run(self, input):
        self._calls.append(ToolCall("lookup", {"id": 1}))
        return AgentExecution(input=input, tool_calls=self._calls)


class InconsistentAdapter:
    """Reports a failure through the error only, leaving the status 'completed'."""

    def run(self, input):
        error = RuntimeError("x") if input == "fail" else None
        return AgentExecution(input=input, error=error)


class BadTraceAdapter:
    def run(self, input):
        return AgentExecution(
            input=input, tool_calls=[ToolCall("lookup")], trace=["not a dict", {"no": "event"}]
        )


def test_raising_adapter_is_rejected():
    with pytest.raises(AssertionError, match="not raised"):
        CONTRACT.test_agent_failure_is_reported_not_raised(RaisingAdapter(), "fail")


def test_adapter_returning_a_dict_is_rejected():
    with pytest.raises(AssertionError, match="return type.*returned dict"):
        CONTRACT.test_run_returns_agent_execution(DictAdapter(), "hello")


def test_adapter_leaking_tool_calls_is_rejected():
    with pytest.raises(AssertionError, match="nothing leaks"):
        CONTRACT.test_nothing_leaks_between_runs(LeakyAdapter(), "go")


def test_inconsistent_status_is_rejected():
    with pytest.raises(AssertionError, match="consistent"):
        CONTRACT.test_status_error_and_succeeded_are_consistent(InconsistentAdapter(), "ok", "fail")


def test_invalid_trace_entries_are_rejected():
    with pytest.raises(AssertionError, match="'event' key"):
        CONTRACT.test_trace_entries_are_dicts_with_an_event_key(BadTraceAdapter(), "go")


def test_failure_message_includes_the_execution_summary():
    with pytest.raises(AssertionError, match="status: completed"):
        CONTRACT.test_status_error_and_succeeded_are_consistent(InconsistentAdapter(), "ok", "fail")
