"""The five tools of the puppet for Pydantic AI: the shared logic, faults as retries."""

from __future__ import annotations

import functools
from collections.abc import Callable
from pathlib import Path
from typing import Any

from puppet_tools import TOOL_NAMES, ToolFault
from puppet_tools import Purchasing as SharedPurchasing
from puppet_world import World
from pydantic_ai import ModelRetry

# One retry by the brain, plus the failed attempts Pydantic AI tolerates before it aborts.
PLACE_ORDER_RETRIES = 2


def _retrying(method: Callable[..., Any]) -> Callable[..., Any]:
    """Ask the model to try again when the tool raises a ``ToolFault``."""

    @functools.wraps(method)
    def tool(*args: Any, **kwargs: Any) -> Any:
        try:
            return method(*args, **kwargs)
        except ToolFault as fault:
            raise ModelRetry(str(fault)) from fault

    return tool


class Purchasing(SharedPurchasing):
    """The shared backends, each tool turning a fault into a Pydantic AI retry."""

    def __init__(self, world: World, skills_dir: Path) -> None:
        super().__init__(world, skills_dir)
        for name in TOOL_NAMES:
            setattr(self, name, _retrying(getattr(self, name)))
