"""Wiring of the shared puppet contract to the OpenAI Agents SDK implementation."""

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
def agent(puppet_world: dict[str, str], puppet_model: str, puppet_bedrock_model_id: str):
    # Imported here, so that collecting the folder works without the openai-agents extra:
    # each test module skips itself with importorskip.
    from openai_agents_puppet import build_agent, load_world

    from pytest_agent_bdd.integrations.openai_agents import OpenAIAgentsAdapter

    # pytest-bdd resolves this fixture when the When step runs, after the Given step.
    world = load_world(PUPPET / "worlds" / f"{puppet_world['name']}.json")
    built = build_agent(world, PUPPET / "skills", puppet_model, puppet_bedrock_model_id)
    return OpenAIAgentsAdapter(built)
