"""The scripted model of the puppet: reads the last tool result, chooses the next call."""

from __future__ import annotations

from typing import Any

from puppet_brain import Call, decide
from pydantic_ai import ModelResponse, TextPart, ToolCallPart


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
    turn = decide(prompt, returns, failed_orders)
    if isinstance(turn, Call):
        call_count = sum(1 for m in messages for p in m.parts if p.part_kind == "tool-call")
        call_id = f"call-{call_count + 1}"
        return ModelResponse(parts=[ToolCallPart(turn.tool, turn.arguments, call_id)])
    return ModelResponse(parts=[TextPart(turn.text)])
