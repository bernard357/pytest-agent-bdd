"""Deterministic stub model for the OpenAI Agents SDK: scripted responses, no API key."""

from __future__ import annotations

from agents import ModelResponse, Usage
from agents.models.interface import Model
from openai.types.responses import (
    ResponseFunctionToolCall,
    ResponseOutputMessage,
    ResponseOutputText,
)


def tool_call(name: str, arguments: str, call_id: str) -> ResponseFunctionToolCall:
    return ResponseFunctionToolCall(
        type="function_call", name=name, arguments=arguments, call_id=call_id
    )


def message(text: str) -> ResponseOutputMessage:
    content = ResponseOutputText(type="output_text", text=text, annotations=[])
    return ResponseOutputMessage(
        id="msg", type="message", role="assistant", status="completed", content=[content]
    )


class StubModel(Model):
    """Returns one scripted list of output items per model request."""

    def __init__(self, *turns: list) -> None:
        self.turns = list(turns)

    async def get_response(self, *args, **kwargs) -> ModelResponse:
        if not self.turns:
            raise RuntimeError("stub model has no scripted turn left")
        usage = Usage(requests=1, input_tokens=3, output_tokens=2, total_tokens=5)
        return ModelResponse(output=self.turns.pop(0), usage=usage, response_id=None)

    def stream_response(self, *args, **kwargs):
        raise NotImplementedError("the adapter runs agents synchronously")
