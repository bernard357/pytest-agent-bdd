"""The adapter contract applied to CallableAdapter."""

import pytest

from pytest_agent_bdd import AdapterContract, CallableAdapter


def deterministic_agent(input, tools):
    if input == "fail":
        raise RuntimeError("agent crashed")
    if input == "tools":
        tools.record("lookup_order", result="found", order_id="ORD-1")
        tools.record("process_refund", result="done", order_id="ORD-1", amount=10)
    return "ok"


class TestCallableAdapterContract(AdapterContract):
    @pytest.fixture
    def adapter(self):
        return CallableAdapter(deterministic_agent)

    @pytest.fixture
    def succeeding_input(self):
        return "hello"

    @pytest.fixture
    def failing_input(self):
        return "fail"

    @pytest.fixture
    def tool_calling_input(self):
        return "tools"
