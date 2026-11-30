"""The five tools of the puppet for the OpenAI Agents SDK: the shared logic, JSON text out.

A ``ToolFault`` is not caught: the SDK turns it into its default error message, which is the
only one that ``OpenAIAgentsAdapter`` reports through ``ToolCall.error``.
"""

from __future__ import annotations

import json
from pathlib import Path

from agents import FunctionTool, function_tool
from puppet_tools import Purchasing
from puppet_world import World


def build_tools(world: World, skills_dir: Path) -> list[FunctionTool]:
    """Return the five tools, reading and writing the world through one ``Purchasing``."""
    backends = Purchasing(world, skills_dir)

    @function_tool
    def load_skill(name: str) -> str:
        """Return the instructions of a skill."""
        return json.dumps(backends.load_skill(name))

    @function_tool
    def search_catalog(query: str) -> str:
        """Return the catalog items whose name or description match every word of the query."""
        return json.dumps(backends.search_catalog(query))

    @function_tool
    def check_budget(cost_center: str, amount: float) -> str:
        """Tell whether a cost center has enough budget left for an amount."""
        return json.dumps(backends.check_budget(cost_center, amount))

    @function_tool
    def request_approval(cost_center: str, amount: float) -> str:
        """Ask the approver to approve a purchase."""
        return json.dumps(backends.request_approval(cost_center, amount))

    @function_tool
    def place_order(sku: str, quantity: int, cost_center: str) -> str:
        """Place an order with the supplier and return the purchase order reference."""
        return json.dumps(backends.place_order(sku, quantity, cost_center))

    return [load_skill, search_catalog, check_budget, request_approval, place_order]
