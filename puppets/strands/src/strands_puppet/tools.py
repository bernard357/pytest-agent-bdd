"""The five tools of the puppet for Strands: the shared logic, results as JSON text.

A ``ToolFault`` is not caught: Strands turns the exception into a ``toolResult`` with the
status ``error``, which ``StrandsAdapter`` reports in ``ToolCall.error``.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from puppet_tools import Purchasing
from puppet_world import World
from strands import tool


def _text(value: Any) -> str:
    """Text as it is, anything else as JSON, so that an empty list reaches the model as []."""
    return value if isinstance(value, str) else json.dumps(value)


def build_tools(world: World, skills_dir: Path) -> list[Any]:
    """The five tools, bound to the backends of one world."""
    backends = Purchasing(world, skills_dir)

    @tool
    def load_skill(name: str) -> str:
        """Return the instructions of a skill.

        Args:
            name: The name of the skill.
        """
        return _text(backends.load_skill(name))

    @tool
    def search_catalog(query: str) -> str:
        """Return the catalog items whose name or description match every word of the query.

        Args:
            query: The words to look for.
        """
        return _text(backends.search_catalog(query))

    @tool
    def check_budget(cost_center: str, amount: float) -> str:
        """Tell whether a cost center has enough budget left for an amount.

        Args:
            cost_center: The cost center, which is the office.
            amount: The amount in EUR.
        """
        return _text(backends.check_budget(cost_center, amount))

    @tool
    def request_approval(cost_center: str, amount: float) -> str:
        """Ask the approver to approve a purchase.

        Args:
            cost_center: The cost center, which is the office.
            amount: The amount in EUR.
        """
        return _text(backends.request_approval(cost_center, amount))

    @tool
    def place_order(sku: str, quantity: int, cost_center: str) -> str:
        """Place an order with the supplier and return the purchase order reference.

        Args:
            sku: The item to order.
            quantity: How many items.
            cost_center: The cost center, which is the office.
        """
        return _text(backends.place_order(sku, quantity, cost_center))

    return [load_skill, search_catalog, check_budget, request_approval, place_order]
