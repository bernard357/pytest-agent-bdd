"""Deterministic stub model for Strands Agents: scripted Converse events, no AWS credentials."""

from __future__ import annotations

import json
from collections.abc import AsyncIterable
from typing import Any

from strands.models import Model

USAGE = {"inputTokens": 3, "outputTokens": 2, "totalTokens": 5}


def text_turn(text: str) -> list[dict[str, Any]]:
    """Converse stream events of an assistant message with a text answer."""
    return _turn([{"text": text}], "end_turn")


def tool_turn(*calls: tuple[str, dict[str, Any], str]) -> list[dict[str, Any]]:
    """Converse stream events of a message requesting tools: (name, arguments, tool use id)."""
    blocks = [{"toolUse": {"name": n, "input": a, "toolUseId": i}} for n, a, i in calls]
    return _turn(blocks, "tool_use")


def _turn(blocks: list[dict[str, Any]], stop_reason: str) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = [{"messageStart": {"role": "assistant"}}]
    for index, block in enumerate(blocks):
        if "text" in block:
            events += [
                {"contentBlockStart": {"contentBlockIndex": index, "start": {}}},
                {
                    "contentBlockDelta": {
                        "contentBlockIndex": index,
                        "delta": {"text": block["text"]},
                    }
                },
            ]
        else:
            use = block["toolUse"]
            start = {"toolUse": {"name": use["name"], "toolUseId": use["toolUseId"]}}
            events += [
                {"contentBlockStart": {"contentBlockIndex": index, "start": start}},
                {
                    "contentBlockDelta": {
                        "contentBlockIndex": index,
                        "delta": {"toolUse": {"input": json.dumps(use["input"])}},
                    }
                },
            ]
        events.append({"contentBlockStop": {"contentBlockIndex": index}})
    events += [
        {"messageStop": {"stopReason": stop_reason}},
        {"metadata": {"usage": dict(USAGE), "metrics": {"latencyMs": 7}}},
    ]
    return events


class StubModel(Model):
    """Returns one scripted list of stream events per model request."""

    def __init__(self, *turns: list[dict[str, Any]]) -> None:
        self.turns = list(turns)

    def update_config(self, **model_config: Any) -> None:
        pass

    def get_config(self) -> Any:
        return {}

    def structured_output(self, *args: Any, **kwargs: Any) -> Any:
        raise NotImplementedError("the adapter does not use structured output")

    async def stream(self, *args: Any, **kwargs: Any) -> AsyncIterable[dict[str, Any]]:
        if not self.turns:
            raise RuntimeError("stub model has no scripted turn left")
        for event in self.turns.pop(0):
            yield event
