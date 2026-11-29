"""The scripted chat model of the puppet: reads the last tool result, chooses the next call."""

from __future__ import annotations

import json
from typing import Any

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from puppet_brain import Call, decide


def _content(message: ToolMessage) -> Any:
    """The result of a tool: ToolNode sends dicts and lists as JSON text."""
    if isinstance(message.content, str):
        try:
            return json.loads(message.content)
        except ValueError:
            return message.content
    return message.content


def _history(messages: list[BaseMessage]) -> tuple[str, list[tuple[str, Any]], int]:
    """The request, the tool returns in order as (tool, content), and the failed orders."""
    prompt, returns, failed_orders = "", [], 0
    for message in messages:
        if isinstance(message, HumanMessage) and not prompt:
            prompt = str(message.content)
        elif isinstance(message, ToolMessage) and message.status == "error":
            failed_orders += message.name == "place_order"
        elif isinstance(message, ToolMessage):
            returns.append((message.name or "", _content(message)))
    return prompt, returns, failed_orders


class ScriptedChatModel(BaseChatModel):
    """A chat model that follows the purchase-request skill without calling any service."""

    @property
    def _llm_type(self) -> str:
        return "scripted-puppet"

    def bind_tools(self, tools: Any, **kwargs: Any) -> ScriptedChatModel:
        """The script knows its tools: nothing to bind."""
        return self

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> ChatResult:
        prompt, returns, failed_orders = _history(messages)
        turn = decide(prompt, returns, failed_orders)
        if isinstance(turn, Call):
            call_count = sum(len(getattr(m, "tool_calls", None) or []) for m in messages)
            call = {"name": turn.tool, "args": turn.arguments, "id": f"call-{call_count + 1}"}
            message = AIMessage(content="", tool_calls=[call])
        else:
            message = AIMessage(content=turn.text)
        return ChatResult(generations=[ChatGeneration(message=message)])
