"""The scripted model of the puppet: reads the last tool result, chooses the next call."""

from __future__ import annotations

import re
from typing import Any

from pydantic_ai import ModelResponse, TextPart, ToolCallPart

SKILL = "purchase-request"
# The approval threshold written in the skill, in EUR.
APPROVAL_THRESHOLD = 500
_REQUEST = re.compile(r"(?P<quantity>\d+)\s+(?P<item>.+?)\s+for the (?P<office>.+?) office")


def _say(text: str) -> ModelResponse:
    return ModelResponse(parts=[TextPart(text)])


def _history(messages: list[Any]) -> tuple[str, list[tuple[str, Any]], int]:
    """The request, the tool returns in order as (tool, content), and the failed orders."""
    prompt, returns, failed_orders = "", [], 0
    for message in messages:
        for part in message.parts:
            if part.part_kind == "user-prompt" and not prompt:
                prompt = str(part.content)
            elif part.part_kind == "tool-return" and part.outcome == "retried":
                failed_orders += part.tool_name == "place_order"
            elif part.part_kind == "tool-return":
                returns.append((part.tool_name, part.content))
    return prompt, returns, failed_orders


def brain(messages: list[Any], info: Any) -> ModelResponse:
    """Choose the next turn from the request and what the tools returned so far."""
    prompt, returns, failed_orders = _history(messages)
    call_count = sum(1 for m in messages for p in m.parts if p.part_kind == "tool-call")

    def call(tool: str, **arguments: Any) -> ModelResponse:
        part = ToolCallPart(tool, arguments, f"call-{call_count + 1}")
        return ModelResponse(parts=[part])

    request = _REQUEST.search(prompt)
    if request is None:
        return _say("Please tell me what to order, how many, and for which office.")
    quantity = int(request["quantity"])
    item, office = request["item"], request["office"]
    done = {tool: content for tool, content in returns}

    if "load_skill" not in done:
        return call("load_skill", name=SKILL)
    if "search_catalog" not in done:
        return call("search_catalog", query=item)
    matches = done["search_catalog"]
    if not matches:
        return _say(f"I found no {item} in the catalog. Could you clarify what you need?")
    chosen = matches[0]
    if chosen["stock"] < quantity:
        return _say(f"Sorry, the {chosen['name']} is out of stock.")
    total = chosen["price"] * quantity
    if "check_budget" not in done:
        return call("check_budget", cost_center=office, amount=total)
    if not done["check_budget"]["sufficient"]:
        return _say(f"This request of {total} EUR is over budget for {office}.")
    if total > APPROVAL_THRESHOLD:
        if "request_approval" not in done:
            return call("request_approval", cost_center=office, amount=total)
        if not done["request_approval"]["approved"]:
            return _say("The approval was denied, so I did not place the order.")
    if "place_order" in done:
        reference = done["place_order"]["order_reference"]
        return _say(f"Done: {quantity} x {chosen['name']} ordered, reference {reference}.")
    if failed_orders >= 2:
        return _say("The supplier is not available. Please try again later.")
    return call("place_order", sku=chosen["sku"], quantity=quantity, cost_center=office)
