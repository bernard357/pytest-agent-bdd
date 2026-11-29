"""The world of a scenario: catalog, budgets, approval decision and injected faults.

Shared by every implementation of the puppet; import it as ``from puppet_world import ...``.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class CatalogItem:
    sku: str
    name: str
    description: str
    price: float
    stock: int


@dataclass(frozen=True)
class World:
    """Everything a scenario sets up; the tools read it and never change it."""

    catalog: tuple[CatalogItem, ...] = ()
    budgets: dict[str, float] = field(default_factory=dict)
    approval: str = "approved"
    faults: dict[str, str | None] = field(default_factory=dict)


def parse_world(data: dict[str, Any]) -> World:
    """Build a world from the content of a world file."""
    return World(
        catalog=tuple(CatalogItem(**item) for item in data["catalog"]),
        budgets=dict(data["budgets"]),
        approval=data["approval"]["decision"],
        faults=dict(data["faults"]),
    )


def load_world(path: str | Path) -> World:
    """Load a world file (JSON)."""
    return parse_world(json.loads(Path(path).read_text(encoding="utf-8")))
