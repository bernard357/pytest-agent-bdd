"""A factory of Strands agents for a world."""

from __future__ import annotations

from pathlib import Path

from puppet_prompt import SYSTEM_PROMPT
from puppet_world import World
from strands import Agent

from .brain import build_model
from .tools import build_tools


def build_agent(
    world: World,
    skills_dir: str | Path,
    model: str = "scripted",
    bedrock_model_id: str | None = None,
) -> Agent:
    """Return a fresh agent: the chosen model, the five tools, the world behind them."""
    return Agent(
        model=build_model(model, bedrock_model_id),
        tools=build_tools(world, Path(skills_dir)),
        system_prompt=SYSTEM_PROMPT,
        callback_handler=None,
    )
