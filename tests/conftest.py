import pytest
from flaky_agent import FlakyAgent

from pytest_agent_bdd import CallableAdapter


@pytest.fixture
def flaky_agent() -> CallableAdapter:
    return CallableAdapter(FlakyAgent())
