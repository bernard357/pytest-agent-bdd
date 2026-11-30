"""A factory of OpenAI Agents SDK agents for a world."""

from __future__ import annotations

from pathlib import Path

from agents import Agent, Model, set_tracing_disabled
from puppet_prompt import SYSTEM_PROMPT
from puppet_world import World

from .brain import ScriptedModel
from .tools import build_tools


def build_model(model: str = "scripted", bedrock_model_id: str | None = None) -> Model:
    """The scripted model, or a ``LitellmModel`` on Amazon Bedrock for ``bedrock``."""
    if model == "scripted":
        return ScriptedModel()
    if model == "bedrock":
        if not bedrock_model_id:
            raise ValueError("A Bedrock model id is required for the bedrock model")
        # Imported here: it needs the openai-agents[litellm] requirements.
        from agents.extensions.models.litellm_model import LitellmModel

        return LitellmModel(f"bedrock/{bedrock_model_id}")
    raise ValueError(f"Unknown puppet model: {model!r}")


def build_agent(
    world: World,
    skills_dir: str | Path,
    model: str = "scripted",
    bedrock_model_id: str | None = None,
) -> Agent:
    """Return a fresh agent: the chosen model, the five tools, the world behind them.

    Tracing is disabled, so that nothing is exported to OpenAI: the puppet runs offline.
    """
    set_tracing_disabled(True)
    return Agent(
        name="purchasing-puppet",
        instructions=SYSTEM_PROMPT,
        model=build_model(model, bedrock_model_id),
        tools=build_tools(world, Path(skills_dir)),
    )
