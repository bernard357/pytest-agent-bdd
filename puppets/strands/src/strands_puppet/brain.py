"""The models of the puppet: a scripted one, and Amazon Bedrock for the live mode."""

from __future__ import annotations

import json
from collections.abc import AsyncIterable
from typing import Any

from puppet_brain import Call, decide
from strands.models import Model


def _content(blocks: list[Any]) -> Any:
    """The result of a tool: text blocks, JSON when it parses (load_skill returns prose)."""
    text = "".join(block["text"] for block in blocks if "text" in block)
    try:
        return json.loads(text)
    except ValueError:
        return text


def _history(messages: list[Any]) -> tuple[str, list[tuple[str, Any]], int]:
    """The request, the tool returns in order as (tool, content), and the failed orders."""
    prompt, returns, failed_orders = "", [], 0
    names: dict[str, str] = {}
    for message in messages:
        for block in message.get("content", []):
            if "text" in block and message["role"] == "user" and not prompt:
                prompt = block["text"]
            elif "toolUse" in block:
                names[block["toolUse"]["toolUseId"]] = block["toolUse"]["name"]
            elif "toolResult" in block:
                result = block["toolResult"]
                name = names.get(result["toolUseId"], "")
                if result.get("status") == "error":
                    failed_orders += name == "place_order"
                else:
                    returns.append((name, _content(result["content"])))
    return prompt, returns, failed_orders


def _tokens(value: Any) -> int:
    """A rough count, a quarter of the characters, so that the token budget has a value."""
    return max(1, len(json.dumps(value, default=str)) // 4)


class ScriptedModel(Model):
    """A model provider that follows the purchase-request skill without calling any service."""

    def __init__(self) -> None:
        self.config: dict[str, Any] = {"model_id": "scripted"}

    def update_config(self, **model_config: Any) -> None:
        self.config.update(model_config)

    def get_config(self) -> Any:
        return self.config

    def structured_output(
        self, output_model: Any, prompt: Any, system_prompt: Any = None, **kwargs: Any
    ):
        raise NotImplementedError("The scripted model has no structured output")

    async def stream(
        self, messages: Any, tool_specs: Any = None, system_prompt: Any = None, **kwargs: Any
    ) -> AsyncIterable[Any]:
        """Choose the next turn from the request and what the tools returned so far."""
        prompt, returns, failed_orders = _history(messages)
        turn = decide(prompt, returns, failed_orders)
        yield {"messageStart": {"role": "assistant"}}
        if isinstance(turn, Call):
            call_count = sum(1 for m in messages for b in m["content"] if "toolUse" in b)
            start = {"toolUse": {"name": turn.tool, "toolUseId": f"call-{call_count + 1}"}}
            yield {"contentBlockStart": {"contentBlockIndex": 0, "start": start}}
            delta = {"toolUse": {"input": json.dumps(turn.arguments)}}
            yield {"contentBlockDelta": {"contentBlockIndex": 0, "delta": delta}}
            reason, output = "tool_use", turn.arguments
        else:
            yield {"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"text": turn.text}}}
            reason, output = "end_turn", turn.text
        yield {"contentBlockStop": {"contentBlockIndex": 0}}
        yield {"messageStop": {"stopReason": reason}}
        usage = {
            "inputTokens": _tokens(messages),
            "outputTokens": _tokens(output),
        }
        usage["totalTokens"] = usage["inputTokens"] + usage["outputTokens"]
        yield {"metadata": {"usage": usage, "metrics": {"latencyMs": 0}}}


def build_model(model: str = "scripted", bedrock_model_id: str | None = None) -> Model:
    """The scripted model, or a ``BedrockModel`` for ``bedrock``."""
    if model == "scripted":
        return ScriptedModel()
    if model == "bedrock":
        if not bedrock_model_id:
            raise ValueError("A Bedrock model id is required for the bedrock model")
        from strands.models import BedrockModel

        return BedrockModel(model_id=bedrock_model_id, streaming=False)
    raise ValueError(f"Unknown puppet model: {model!r}")
