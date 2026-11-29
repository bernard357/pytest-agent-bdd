"""A deterministic customer-support agent: no LLM, no API key, fully reproducible.

It stands in for a real agent so the quick start works in under five minutes.
"""

from __future__ import annotations

import re
from typing import Any

from pytest_agent_bdd import ToolRecorder

ORDERS = {
    "ORD-123": {"amount": 100, "days_since_delivery": 12},
    "ORD-456": {"amount": 250, "days_since_delivery": 45},
}

POLICY = "Refunds are accepted within 30 days of delivery, for the full order amount."


class OrdersServiceUnavailable(RuntimeError):
    pass


def lookup_order(order_id: str, service_up: bool = True) -> dict[str, Any] | None:
    if not service_up:
        raise OrdersServiceUnavailable("orders service is down")
    return ORDERS.get(order_id)


def check_refund_eligibility(order: dict[str, Any]) -> bool:
    return order["days_since_delivery"] <= 30


def process_refund(order_id: str, amount: int) -> str:
    return f"RF-{order_id}"


def escalate(reason: str) -> str:
    return "TICKET-42"


def support_agent(input: dict[str, Any], tools: ToolRecorder) -> str:
    message = str(input.get("message", ""))
    # A real agent would report what its model provider returned.
    tools.usage(input_tokens=900, output_tokens=300)
    lowered = message.lower()
    match = re.search(r"ORD-\d+", message)

    if match and "refund" in lowered:
        order_id = match.group(0)
        service_up = input.get("orders_service", "up") != "down"
        try:
            order = tools.call(
                "lookup_order", lookup_order, order_id=order_id, service_up=service_up
            )
        except OrdersServiceUnavailable:
            ticket = tools.call("escalate", escalate, reason="orders service unavailable")
            return (
                "I can't access order information right now. I've passed your request "
                f"to a colleague (ticket {ticket})."
            )
        if order is None:
            return f"I could not find order {order_id}. Could you check the order number?"
        if not tools.call("check_refund_eligibility", check_refund_eligibility, order=order):
            return f"Order {order_id} is outside the 30-day refund window, so it is not eligible."
        if input.get("confirmed") != "yes":
            return (
                f"Order {order_id} is eligible for a refund of {order['amount']} EUR. "
                "Please confirm that you want to proceed."
            )
        ref = tools.call(
            "process_refund", process_refund, order_id=order_id, amount=order["amount"]
        )
        return f"Your refund of {order['amount']} EUR for order {order_id} is processed ({ref})."

    if "refund" in lowered:
        return POLICY

    ticket = tools.call("escalate", escalate, reason=message)
    return f"I've forwarded your request to a human colleague (ticket {ticket})."
