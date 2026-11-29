"""Tests of the world loader and the brain, specific to the Pydantic AI implementation."""

from pathlib import Path

import pytest

pytest.importorskip("pydantic_ai")

from pydantic_ai import ModelRequest, ModelResponse, TextPart, ToolCallPart, ToolReturnPart  # noqa: E402
from pydantic_ai.messages import UserPromptPart  # noqa: E402
from pydantic_ai_puppet.brain import brain  # noqa: E402
from pydantic_ai_puppet.world import load_world  # noqa: E402

WORLDS = Path(__file__).resolve().parents[3] / "fixtures" / "puppet" / "worlds"
REQUEST = "Order 3 ergonomic chairs for the Paris office"


def _turn(tool: str, content, call_id: str) -> list:
    return [
        ModelResponse(parts=[ToolCallPart(tool, {}, call_id)]),
        ModelRequest(parts=[ToolReturnPart(tool, content, call_id)]),
    ]


def _ask(*history) -> ModelResponse:
    first = ModelRequest(parts=[UserPromptPart(REQUEST)])
    messages = [first]
    for turn in history:
        messages.extend(turn)
    return brain(messages, None)


@pytest.mark.parametrize("path", sorted(WORLDS.glob("*.json")), ids=lambda p: p.stem)
def test_every_world_file_loads(path):
    world = load_world(path)
    assert "Paris" in world.budgets
    assert world.approval in {"approved", "denied"}


def test_supplier_down_world_sets_the_fault():
    assert load_world(WORLDS / "supplier-down.json").faults["place_order"]
    assert not load_world(WORLDS / "happy.json").faults["place_order"]


def test_the_brain_loads_the_skill_first():
    part = _ask().parts[0]
    assert (part.tool_name, part.args) == ("load_skill", {"name": "purchase-request"})


def test_the_brain_asks_for_a_clear_request():
    response = brain([ModelRequest(parts=[UserPromptPart("hello")])], None)
    assert isinstance(response.parts[0], TextPart)


def test_the_brain_stops_after_one_retry_of_the_order():
    item = {"sku": "CH-100", "name": "Ergonomic chair", "price": 120, "stock": 10}
    history = [
        _turn("load_skill", "text", "1"),
        _turn("search_catalog", [item], "2"),
        _turn("check_budget", {"remaining": 5000, "sufficient": True}, "3"),
    ]
    failure = lambda cid: [  # noqa: E731
        ModelResponse(parts=[ToolCallPart("place_order", {}, cid)]),
        ModelRequest(parts=[ToolReturnPart("place_order", "failed", cid, outcome="retried")]),
    ]
    assert _ask(*history).parts[0].tool_name == "place_order"
    assert _ask(*history, failure("4")).parts[0].tool_name == "place_order"
    last = _ask(*history, failure("4"), failure("5")).parts[0]
    assert "try again later" in last.content
