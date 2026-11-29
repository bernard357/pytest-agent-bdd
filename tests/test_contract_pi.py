"""The adapter contract applied to PiAdapter, with a fake ``pi`` program."""

import pytest
from test_pi import FAKE, FIXTURES

from pytest_agent_bdd import AdapterContract
from pytest_agent_bdd.integrations.pi import PiAdapter, PiAgent


class RoutingAdapter(PiAdapter):
    """Chooses the replayed stream from the input, so one adapter serves every run."""

    def run(self, input):
        fixture = {"fail": "model_error", "tools": "tool_call"}.get(input, "plain")
        agent = PiAgent(
            cwd=self.agent.cwd,
            executable=FAKE,
            env={"PI_FAKE_FIXTURE": str(FIXTURES / f"{fixture}.jsonl")},
        )
        return PiAdapter(agent).run(input)


class TestPiAdapterContract(AdapterContract):
    @pytest.fixture
    def adapter(self, tmp_path):
        return RoutingAdapter(PiAgent(cwd=tmp_path))

    @pytest.fixture
    def succeeding_input(self):
        return "hello"

    @pytest.fixture
    def failing_input(self):
        return "fail"

    @pytest.fixture
    def tool_calling_input(self):
        return "tools"
