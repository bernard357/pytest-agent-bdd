"""The adapter contract applied to StrandsAdapter, with a scripted stub model."""

import pytest

pytest.importorskip("strands.types")

from strands import Agent, tool  # noqa: E402
from strands_stub import StubModel, text_turn, tool_turn  # noqa: E402

from pytest_agent_bdd import AdapterContract  # noqa: E402
from pytest_agent_bdd.integrations.strands import StrandsAdapter  # noqa: E402


@tool
def lookup_order(order_id: str) -> str:
    """Look an order up."""
    return "found"


@tool
def process_refund(order_id: str) -> str:
    """Refund an order."""
    return "done"


class RoutingModel(StubModel):
    """Chooses the scripted turns from the last message, so one adapter serves every run."""

    async def stream(self, messages, *args, **kwargs):
        last = str(messages[-1])
        if "fail" in last:
            raise RuntimeError("model crashed")
        if "tools" in last and "toolResult" not in last:
            self.turns = [
                tool_turn(
                    ("lookup_order", {"order_id": "ORD-1"}, "c1"),
                    ("process_refund", {"order_id": "ORD-1"}, "c2"),
                )
            ]
        else:
            self.turns = [text_turn("ok")]
        async for event in super().stream(messages, *args, **kwargs):
            yield event


class TestStrandsAdapterContract(AdapterContract):
    @pytest.fixture
    def adapter(self):
        agent = Agent(
            model=RoutingModel(),
            tools=[lookup_order, process_refund],
            callback_handler=None,
        )
        return StrandsAdapter(agent)

    @pytest.fixture
    def succeeding_input(self):
        return "hello"

    @pytest.fixture
    def failing_input(self):
        return "fail"

    @pytest.fixture
    def tool_calling_input(self):
        return "use the tools"
