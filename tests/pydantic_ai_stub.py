"""Scripted models for Pydantic AI: offline, deterministic, no provider credentials."""

from __future__ import annotations

from typing import Any

from pydantic_ai import ModelResponse, TextPart, ToolCallPart, models
from pydantic_ai.models.function import FunctionModel

# Any request to a real model fails the test instead of reaching a provider.
models.ALLOW_MODEL_REQUESTS = False


def text_turn(text: str) -> ModelResponse:
    """A model response with a text answer."""
    return ModelResponse(parts=[TextPart(text)])


def tool_turn(*calls: tuple[str, dict[str, Any], str]) -> ModelResponse:
    """A model response requesting tools: (name, arguments, tool call id)."""
    return ModelResponse(parts=[ToolCallPart(name, args, call_id) for name, args, call_id in calls])


def scripted(*turns: ModelResponse) -> FunctionModel:
    """A model that returns one scripted response per request, in order."""
    remaining = list(turns)

    def respond(messages: list[Any], info: Any) -> ModelResponse:
        if not remaining:
            raise RuntimeError("scripted model has no turn left")
        return remaining.pop(0)

    return FunctionModel(respond)
