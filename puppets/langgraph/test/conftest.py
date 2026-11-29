"""Wiring of the shared puppet contract to the LangGraph implementation."""

import sys
from pathlib import Path

import pytest
from pytest_bdd import given, parsers

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, str(HERE.parents[1] / "common"))

from puppet_steps import *  # noqa: E402,F401,F403

PUPPET = HERE.parents[2] / "fixtures" / "puppet"


class FreshGraph:
    """Build a new graph for every run, so that no state leaks between runs.

    ``LangGraphAdapter`` takes a graph and only calls ``stream`` on it. The steps of the
    package send ``{"message": text}``, which the adapter passes to the graph as it is, so
    ``stream`` turns it into the ``messages`` that the graph expects.
    """

    def __init__(self, build):
        self.build = build

    def stream(self, payload, *args, **kwargs):
        if "message" in payload:
            payload = {"messages": [("user", payload["message"])]}
        return self.build().stream(payload, *args, **kwargs)


@pytest.fixture
def puppet_world() -> dict[str, str]:
    """The world chosen by the Given step; read when the agent runs."""
    return {}


@given(parsers.parse('the puppet world "{name}"'))
def given_puppet_world(puppet_world: dict[str, str], name: str) -> None:
    puppet_world["name"] = name


@pytest.fixture
def agent(puppet_world: dict[str, str], puppet_model: str, puppet_bedrock_model_id: str):
    # Imported here, so that collecting the folder works without the langgraph extra:
    # each test module skips itself with importorskip.
    from langgraph_puppet import build_agent, load_world

    from pytest_agent_bdd.integrations.langgraph import LangGraphAdapter

    def fresh_graph():
        world = load_world(PUPPET / "worlds" / f"{puppet_world['name']}.json")
        return build_agent(world, PUPPET / "skills", puppet_model, puppet_bedrock_model_id)

    return LangGraphAdapter(FreshGraph(fresh_graph))


# Scenarios that this implementation cannot pass, and why. The contract is not changed for
# one framework: each one is an expected failure, strict so that it turns red once fixed.
KNOWN_GAPS = {
    "test_the_run_stays_within_its_token_budget": (
        "LangGraphAdapter does not report token usage yet"
    ),
}


def pytest_collection_modifyitems(items):
    for item in items:
        reason = KNOWN_GAPS.get(getattr(item, "originalname", item.name))
        if reason and str(HERE) in str(item.fspath):
            item.add_marker(pytest.mark.xfail(reason=reason, strict=True))
