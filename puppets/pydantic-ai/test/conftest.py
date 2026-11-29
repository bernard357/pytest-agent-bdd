"""Wiring of the shared puppet contract to the Pydantic AI implementation."""

import sys
from pathlib import Path

import pytest
from pytest_bdd import given, parsers

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, str(HERE.parents[1] / "common"))

from puppet_steps import *  # noqa: E402,F401,F403

PUPPET = HERE.parents[2] / "fixtures" / "puppet"


@pytest.fixture
def puppet_world() -> dict[str, str]:
    """The world chosen by the Given step; read when the agent runs."""
    return {}


@given(parsers.parse('the puppet world "{name}"'))
def given_puppet_world(puppet_world: dict[str, str], name: str) -> None:
    puppet_world["name"] = name


@pytest.fixture
def agent(puppet_world: dict[str, str]):
    # Imported here, so that collecting the folder works without the pydantic-ai extra:
    # each test module skips itself with importorskip.
    from pydantic_ai_puppet import build_agent, load_world

    from pytest_agent_bdd.integrations.pydantic_ai import PydanticAIAdapter

    def fresh_agent():
        world = load_world(PUPPET / "worlds" / f"{puppet_world['name']}.json")
        return build_agent(world, PUPPET / "skills")

    return PydanticAIAdapter(fresh_agent)


@pytest.fixture
def recording_metadata() -> dict[str, str]:
    """Stored in each cassette, so that a recording says which model produced it."""
    return {"model": "scripted-brain (pydantic_ai FunctionModel)"}
