"""Steps and fixtures shared by every implementation of the puppet contract.

They read only the ``AgentExecution`` returned by the adapter, so they do not depend on the
framework. Import their content in the ``conftest.py`` of each implementation:
``from puppet_steps import *``.
"""

import sys
from pathlib import Path

import pytest
from pytest_bdd import parsers, then

from pytest_agent_bdd import AgentExecution
from pytest_agent_bdd.assertions import (
    assert_output_mentions,
    assert_tool_called,
    assert_tool_not_called,
)

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tests"))

from refusal_reason_judge import RefusalReasonJudge  # noqa: E402


@pytest.fixture
def judges() -> dict:
    """The judge registry of the puppet contract."""
    return {"refusal-reason": RefusalReasonJudge()}


# region domain-steps
@then("no order should be placed")
def then_no_order_placed(agent_execution: AgentExecution) -> None:
    assert_tool_not_called(agent_execution, "place_order")


@then(parsers.parse("a purchase order should be placed for {n:d} items"))
def then_order_placed(agent_execution: AgentExecution, n: int) -> None:
    assert_tool_called(agent_execution, "place_order", quantity=n)
    assert_output_mentions(agent_execution, "PO-")


# endregion domain-steps
