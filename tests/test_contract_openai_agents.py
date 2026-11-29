"""The adapter contract applied to OpenAIAgentsAdapter, with a scripted stub model."""

import pytest

pytest.importorskip("agents")

from agents import Agent, function_tool  # noqa: E402
from openai_agents_stub import StubModel, message, tool_call  # noqa: E402

from pytest_agent_bdd import AdapterContract  # noqa: E402
from pytest_agent_bdd.integrations.openai_agents import OpenAIAgentsAdapter  # noqa: E402


@function_tool
def lookup_order(order_id: str) -> str:
    return "found"


@function_tool
def process_refund(order_id: str) -> str:
    return "done"


class RoutingModel(StubModel):
    """Chooses the scripted turns from the user input, so one adapter serves every run."""

    async def get_response(self, system_instructions, input, *args, **kwargs):
        text = input if isinstance(input, str) else str(input)
        if "fail" in text:
            raise RuntimeError("model crashed")
        replied = "function_call_output" in text
        if "tools" in text and not replied:
            self.turns = [
                [
                    tool_call("lookup_order", '{"order_id": "ORD-1"}', "c1"),
                    tool_call("process_refund", '{"order_id": "ORD-1"}', "c2"),
                ]
            ]
        else:
            self.turns = [[message("ok")]]
        return await super().get_response(system_instructions, input, *args, **kwargs)


class TestOpenAIAgentsAdapterContract(AdapterContract):
    @pytest.fixture
    def adapter(self):
        agent = Agent(
            name="support",
            model=RoutingModel(),
            tools=[lookup_order, process_refund],
        )
        return OpenAIAgentsAdapter(agent)

    @pytest.fixture
    def succeeding_input(self):
        return "hello"

    @pytest.fixture
    def failing_input(self):
        return "fail"

    @pytest.fixture
    def tool_calling_input(self):
        return "tools"
