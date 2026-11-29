"""The adapter contract applied to PydanticAIAdapter, with a scripted model."""

import pytest

pytest.importorskip("pydantic_ai")

from pydantic_ai import Agent, ModelResponse  # noqa: E402
from pydantic_ai.models.function import FunctionModel  # noqa: E402
from pydantic_ai_stub import text_turn, tool_turn  # noqa: E402

from pytest_agent_bdd import AdapterContract  # noqa: E402
from pytest_agent_bdd.integrations.pydantic_ai import PydanticAIAdapter  # noqa: E402


def lookup_order(order_id: str) -> str:
    """Look an order up."""
    return "found"


def process_refund(order_id: str) -> str:
    """Refund an order."""
    return "done"


def respond(messages, info) -> ModelResponse:
    """Chooses the turn from the messages, so one adapter serves every run."""
    last = str(messages[-1].parts[-1])
    if "fail" in last:
        raise RuntimeError("model crashed")
    if "use the tools" in str(messages[0].parts[-1]) and "ToolReturnPart" not in last:
        return tool_turn(
            ("lookup_order", {"order_id": "ORD-1"}, "c1"),
            ("process_refund", {"order_id": "ORD-1"}, "c2"),
        )
    return text_turn("ok")


class TestPydanticAIAdapterContract(AdapterContract):
    @pytest.fixture
    def adapter(self):
        agent = Agent(FunctionModel(respond), tools=[lookup_order, process_refund])
        return PydanticAIAdapter(agent)

    @pytest.fixture
    def succeeding_input(self):
        return "hello"

    @pytest.fixture
    def failing_input(self):
        return "fail"

    @pytest.fixture
    def tool_calling_input(self):
        return "use the tools"
