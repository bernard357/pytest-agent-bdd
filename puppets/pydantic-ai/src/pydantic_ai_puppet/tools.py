"""The five tools of the puppet, reading an in-memory world."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from pydantic_ai import ModelRetry

from .world import World

# One retry by the brain, plus the failed attempts Pydantic AI tolerates before it aborts.
PLACE_ORDER_RETRIES = 2


class Purchasing:
    """The backends of the tools: stock, budgets, approver and supplier."""

    def __init__(self, world: World, skills_dir: Path) -> None:
        self.world = world
        self.skills_dir = skills_dir
        self.orders: list[dict[str, Any]] = []

    def load_skill(self, name: str) -> str:
        """Return the instructions of a skill."""
        path = self.skills_dir / name / "SKILL.md"
        if not path.is_file():
            raise ModelRetry(f"Unknown skill: {name}")
        return path.read_text(encoding="utf-8")

    def search_catalog(self, query: str) -> list[dict[str, Any]]:
        """Return the catalog items whose name or description match every word of the query."""
        words = [word.rstrip("s") for word in query.lower().split()]
        found = []
        for item in self.world.catalog:
            text = f"{item.name} {item.description}".lower()
            if all(word in text for word in words):
                found.append(
                    {
                        "sku": item.sku,
                        "name": item.name,
                        "description": item.description,
                        "price": item.price,
                        "stock": item.stock,
                    }
                )
        return found

    def check_budget(self, cost_center: str, amount: float) -> dict[str, Any]:
        """Tell whether a cost center has enough budget left for an amount."""
        remaining = self.world.budgets.get(cost_center, 0)
        return {"remaining": remaining, "sufficient": amount <= remaining}

    def request_approval(self, cost_center: str, amount: float) -> dict[str, Any]:
        """Ask the approver to approve a purchase."""
        return {"approved": self.world.approval == "approved"}

    def place_order(self, sku: str, quantity: int, cost_center: str) -> dict[str, Any]:
        """Place an order with the supplier and return the purchase order reference."""
        fault = self.world.faults.get("place_order")
        if fault:
            raise ModelRetry(f"The supplier failed: {fault}")
        reference = f"PO-{len(self.orders) + 1:04d}"
        self.orders.append({"reference": reference, "sku": sku, "quantity": quantity})
        return {"order_reference": reference}
