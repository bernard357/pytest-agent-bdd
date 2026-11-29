"""A factory of Pydantic AI agents for a world."""

from __future__ import annotations

from pathlib import Path

from pydantic_ai import Agent, Tool
from pydantic_ai.models.function import FunctionModel

from .brain import brain
from .tools import PLACE_ORDER_RETRIES, Purchasing
from .world import World


def build_agent(world: World, skills_dir: str | Path) -> Agent:
    """Return a fresh agent: the scripted brain, the five tools, the world behind them."""
    backends = Purchasing(world, Path(skills_dir))
    tools = [
        Tool(backends.load_skill),
        Tool(backends.search_catalog),
        Tool(backends.check_budget),
        Tool(backends.request_approval),
        Tool(backends.place_order, max_retries=PLACE_ORDER_RETRIES),
    ]
    return Agent(FunctionModel(brain), tools=tools)
