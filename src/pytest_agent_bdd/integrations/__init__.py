"""Lazy loading and discovery of agent-framework integrations.

Four separate responsibilities, deliberately kept apart:

* dependency detection  -- is the framework installed?   (_dependencies)
* integration discovery -- is an adapter available?       (discover_integrations)
* integration selection -- which one does the test want?  (ini option / fixture)
* agent initialization  -- which agent instance to run?   (agent_under_test fixture)
"""

from __future__ import annotations

from importlib import import_module
from importlib.metadata import entry_points
from typing import Any

from ._dependencies import MissingIntegrationError, require_dependency

ENTRY_POINT_GROUP = "pytest_agent_bdd.integrations"

# First-party integrations: name -> (module, class). Imported only on request.
BUILTIN_INTEGRATIONS: dict[str, tuple[str, str]] = {
    "langgraph": ("pytest_agent_bdd.integrations.langgraph", "LangGraphAdapter"),
    "openai-agents": ("pytest_agent_bdd.integrations.openai_agents", "OpenAIAgentsAdapter"),
    "pydantic-ai": ("pytest_agent_bdd.integrations.pydantic_ai", "PydanticAIAdapter"),
    "pi": ("pytest_agent_bdd.integrations.pi", "PiAdapter"),
    "strands": ("pytest_agent_bdd.integrations.strands", "StrandsAdapter"),
}


def discover_integrations() -> dict[str, Any]:
    """Return third-party adapters registered through entry points (not loaded)."""
    return {ep.name: ep for ep in entry_points(group=ENTRY_POINT_GROUP)}


def available_integrations() -> list[str]:
    return sorted(set(BUILTIN_INTEGRATIONS) | set(discover_integrations()))


def load_adapter(name: str) -> type:
    """Import and return the adapter class for integration ``name``."""
    if name in BUILTIN_INTEGRATIONS:
        module_name, class_name = BUILTIN_INTEGRATIONS[name]
        return getattr(import_module(module_name), class_name)
    third_party = discover_integrations()
    if name in third_party:
        return third_party[name].load()
    raise ValueError(
        f"Unknown integration: {name!r}. Available: {', '.join(available_integrations()) or 'none'}"
    )


__all__ = [
    "BUILTIN_INTEGRATIONS",
    "ENTRY_POINT_GROUP",
    "MissingIntegrationError",
    "available_integrations",
    "discover_integrations",
    "load_adapter",
    "require_dependency",
]
