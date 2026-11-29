"""A factory of LangGraph agents for a world: an agent node and a tools node."""

from __future__ import annotations

import functools
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import SystemMessage
from langchain_core.tools import StructuredTool
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode
from puppet_prompt import SYSTEM_PROMPT
from puppet_tools import TOOL_NAMES, Purchasing, ToolFault
from puppet_world import World

from .brain import ScriptedChatModel


def build_model(model: str = "scripted", bedrock_model_id: str | None = None) -> BaseChatModel:
    """The scripted chat model, or ``ChatBedrockConverse`` for ``bedrock``."""
    if model == "scripted":
        return ScriptedChatModel()
    if model == "bedrock":
        if not bedrock_model_id:
            raise ValueError("A Bedrock model id is required for the bedrock model")
        # Imported here: it needs the requirements of the live mode.
        from langchain_aws import ChatBedrockConverse

        return ChatBedrockConverse(model=bedrock_model_id)
    raise ValueError(f"Unknown puppet model: {model!r}")


def _as_text(method: Callable[..., Any]) -> Callable[..., Any]:
    """Return the result of a tool as JSON text, as the Pydantic AI puppet sends it.

    LangChain sends a list as content blocks, so an empty list reaches the model as an empty
    message, which a real model reads as a failure of the tool.
    """

    @functools.wraps(method)
    def tool(*args: Any, **kwargs: Any) -> str:
        result = method(*args, **kwargs)
        return result if isinstance(result, str) else json.dumps(result)

    return tool


def build_tools(backends: Purchasing) -> list[StructuredTool]:
    """The five tools, with the name and description of the shared methods."""
    return [
        StructuredTool.from_function(_as_text(getattr(backends, name)), name=name)
        for name in TOOL_NAMES
    ]


def build_agent(
    world: World,
    skills_dir: str | Path,
    model: str = "scripted",
    bedrock_model_id: str | None = None,
) -> Any:
    """Return a fresh compiled graph: the chosen model, the five tools, the world behind them.

    A ``ToolFault`` becomes an error message that the model reads and may answer.
    """
    tools = build_tools(Purchasing(world, Path(skills_dir)))
    chat_model = build_model(model, bedrock_model_id).bind_tools(tools)

    def agent_node(state: MessagesState) -> dict[str, list]:
        reply = chat_model.invoke([SystemMessage(SYSTEM_PROMPT), *state["messages"]])
        return {"messages": [reply]}

    def route(state: MessagesState) -> str:
        return "tools" if state["messages"][-1].tool_calls else END

    graph = StateGraph(MessagesState)
    graph.add_node("agent", agent_node)
    graph.add_node("tools", ToolNode(tools, handle_tool_errors=(ToolFault,)))
    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", route, ["tools", END])
    graph.add_edge("tools", "agent")
    return graph.compile()
