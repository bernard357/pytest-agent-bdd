"""The scripted model of the puppet: reads the tool outputs, chooses the next call."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import Any

from agents import Model, ModelResponse, Usage
from agents.tool import default_tool_error_function
from openai.types.responses import ResponseFunctionToolCall, ResponseOutputMessage
from openai.types.responses.response_output_text import ResponseOutputText
from puppet_brain import Call, decide

_TOOL_ERROR = default_tool_error_function(None, Exception())  # type: ignore[arg-type]


def _get(item: Any, name: str) -> Any:
    return item.get(name) if isinstance(item, dict) else getattr(item, name, None)


def _text(content: Any) -> str:
    if isinstance(content, str):
        return content
    return " ".join(str(_get(part, "text") or "") for part in content or [])


def _history(items: str | list[Any]) -> tuple[str, list[tuple[str, Any]], int, int]:
    """The request, the tool returns as (tool, content), the failed orders, the calls made."""
    if isinstance(items, str):
        return items, [], 0, 0
    prompt, returns, failed_orders, calls = "", [], 0, 0
    names: dict[str, str] = {}
    for item in items:
        kind = _get(item, "type")
        if kind == "function_call":
            names[_get(item, "call_id")] = _get(item, "name")
            calls += 1
        elif kind == "function_call_output":
            tool, output = names.get(_get(item, "call_id"), ""), _get(item, "output")
            if output == _TOOL_ERROR:
                failed_orders += tool == "place_order"
            else:
                returns.append((tool, json.loads(output)))
        elif _get(item, "role") == "user" and not prompt:
            prompt = _text(_get(item, "content"))
    return prompt, returns, failed_orders, calls


class ScriptedModel(Model):
    """A model that calls ``decide``: deterministic, in process, with no key and no network."""

    async def get_response(self, system_instructions, input, *args: Any, **kwargs: Any):
        prompt, returns, failed_orders, calls = _history(input)
        turn = decide(prompt, returns, failed_orders)
        if isinstance(turn, Call):
            output: Any = ResponseFunctionToolCall(
                type="function_call",
                call_id=f"call-{calls + 1}",
                name=turn.tool,
                arguments=json.dumps(turn.arguments),
            )
        else:
            output = ResponseOutputMessage(
                id="msg-1",
                type="message",
                role="assistant",
                status="completed",
                content=[ResponseOutputText(type="output_text", text=turn.text, annotations=[])],
            )
        return ModelResponse(output=[output], usage=Usage(requests=1), response_id=None)

    def stream_response(self, *args: Any, **kwargs: Any) -> AsyncIterator[Any]:
        raise NotImplementedError("The scripted model does not stream")
