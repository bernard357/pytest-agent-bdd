"""Wiring of the shared puppet contract to the Pi implementation."""

import os
import shutil
import sys
from pathlib import Path

import pytest
from pytest_bdd import given, parsers

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, str(HERE.parents[1] / "common"))

from puppet_steps import *  # noqa: E402,F401,F403

PUPPET = HERE.parents[2] / "fixtures" / "puppet"

# The pi program, or None. Replayed scenarios never build the agent, so they run without it.
PI = os.environ.get("PI_EXECUTABLE") or shutil.which("pi")


@pytest.fixture
def puppet_world() -> dict[str, str]:
    """The world chosen by the Given step; read when the agent runs."""
    return {}


@given(parsers.parse('the puppet world "{name}"'))
def given_puppet_world(puppet_world: dict[str, str], name: str) -> None:
    puppet_world["name"] = name


@pytest.fixture
def agent(puppet_world, puppet_model, puppet_bedrock_model_id, tmp_path_factory):
    if PI is None:
        pytest.skip("the pi program is not installed")
    from pi_puppet.agent import build_agent
    from pi_puppet.brain import ScriptedServer

    from pytest_agent_bdd.integrations.pi import PiAdapter

    def run_with(base_url):
        def fresh_agent():
            return build_agent(
                PUPPET / "worlds" / f"{puppet_world['name']}.json",
                PUPPET / "skills",
                tmp_path_factory.mktemp("pi"),
                puppet_model,
                puppet_bedrock_model_id,
                base_url,
                executable=PI,
            )

        return PiAdapter(fresh_agent)

    if puppet_model == "scripted":
        with ScriptedServer() as server:
            yield run_with(server.base_url)
    else:
        yield run_with(None)
