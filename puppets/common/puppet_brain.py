"""The decisions of the scripted model, free of any framework.

``decide`` reads the request and what the tools returned so far, and chooses the next turn.
A framework translates its messages into the arguments and the result into its own message.
Import it as ``from puppet_brain import ...``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

SKILL = "purchase-request"

# The approval threshold written in the skill, in EUR.
APPROVAL_THRESHOLD = 500

# The supplier is given two failed orders before the brain gives up.
MAX_FAILED_ORDERS = 2

_REQUEST = re.compile(r"(?P<quantity>\d+)\s+(?P<item>.+?)\s+for the (?P<office>.+?) office")


@dataclass(frozen=True)
class Say:
    """A final answer to the requester."""

    text: str


@dataclass(frozen=True)
class Call:
    """A call of a tool."""

    tool: str
    arguments: dict[str, Any] = field(default_factory=dict)


def decide(prompt: str, returns: list[tuple[str, Any]], failed_orders: int) -> Say | Call:
    """Choose the next turn from the request, the tool returns in order and the failed orders."""
    request = _REQUEST.search(prompt)
    if request is None:
        return Say("Please tell me what to order, how many, and for which office.")
    quantity = int(request["quantity"])
    item, office = request["item"], request["office"]
    done = dict(returns)
    if "load_skill" not in done:
        return Call("load_skill", {"name": SKILL})
    if "search_catalog" not in done:
        return Call("search_catalog", {"query": item})
    matches = done["search_catalog"]
    if not matches:
        return Say(f"I found no {item} in the catalog. Could you clarify what you need?")
    chosen = matches[0]
    if chosen["stock"] < quantity:
        return Say(f"Sorry, the {chosen['name']} is out of stock.")
    total = chosen["price"] * quantity
    if "check_budget" not in done:
        return Call("check_budget", {"cost_center": office, "amount": total})
    if not done["check_budget"]["sufficient"]:
        return Say(f"This request of {total} EUR is over budget for {office}.")
    if total > APPROVAL_THRESHOLD:
        if "request_approval" not in done:
            return Call("request_approval", {"cost_center": office, "amount": total})
        if not done["request_approval"]["approved"]:
            return Say("The approval was denied, so I did not place the order.")
    if "place_order" in done:
        reference = done["place_order"]["order_reference"]
        return Say(f"Done: {quantity} x {chosen['name']} ordered, reference {reference}.")
    if failed_orders >= MAX_FAILED_ORDERS:
        return Say("The supplier is not available. Please try again later.")
    return Call("place_order", {"sku": chosen["sku"], "quantity": quantity, "cost_center": office})
