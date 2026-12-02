"""Tests of the world loader, the scripted model and the tools, specific to Strands."""

import asyncio
from pathlib import Path

import pytest

pytest.importorskip("strands.types")

from puppet_world import load_world  # noqa: E402
from strands_puppet import build_agent  # noqa: E402
from strands_puppet.brain import ScriptedModel  # noqa: E402

from pytest_agent_bdd.integrations.strands import StrandsAdapter  # noqa: E402

FIXTURES = Path(__file__).resolve().parents[3] / "fixtures" / "puppet"
WORLDS = FIXTURES / "worlds"
REQUEST = "Order 3 ergonomic chairs for the Paris office"


def _turn(name: str, content, call_id: str, status: str = "success") -> list:
    return [
        {
            "role": "assistant",
            "content": [{"toolUse": {"toolUseId": call_id, "name": name, "input": {}}}],
        },
        {
            "role": "user",
            "content": [
                {
                    "toolResult": {
                        "toolUseId": call_id,
                        "status": status,
                        "content": [{"text": content}],
                    }
                }
            ],
        },
    ]


def _ask(*history) -> list:
    messages = [{"role": "user", "content": [{"text": REQUEST}]}]
    for turn in history:
        messages.extend(turn)

    async def collect():
        return [event async for event in ScriptedModel().stream(messages)]

    return asyncio.run(collect())


def _tool_name(events) -> str | None:
    for event in events:
        start = event.get("contentBlockStart", {}).get("start", {})
        if "toolUse" in start:
            return start["toolUse"]["name"]
    return None


@pytest.mark.parametrize("path", sorted(WORLDS.glob("*.json")), ids=lambda p: p.stem)
def test_every_world_file_loads(path):
    assert "Paris" in load_world(path).budgets


def test_the_model_loads_the_skill_first():
    assert _tool_name(_ask()) == "load_skill"


def test_the_model_reports_usage():
    usage = _ask()[-1]["metadata"]["usage"]
    assert usage["totalTokens"] == usage["inputTokens"] + usage["outputTokens"] > 0


def test_the_model_stops_after_two_failed_orders():
    item = '[{"sku": "CH-100", "name": "Ergonomic chair", "price": 120, "stock": 10}]'
    history = [
        _turn("load_skill", "text", "1"),
        _turn("search_catalog", item, "2"),
        _turn("check_budget", '{"remaining": 5000, "sufficient": true}', "3"),
    ]
    failure = lambda cid: _turn("place_order", "failed", cid, "error")  # noqa: E731
    assert _tool_name(_ask(*history)) == "place_order"
    assert _tool_name(_ask(*history, failure("4"))) == "place_order"
    last = _ask(*history, failure("4"), failure("5"))
    assert _tool_name(last) is None
    assert any(
        "try again later" in e.get("contentBlockDelta", {}).get("delta", {}).get("text", "")
        for e in last
    )


def test_a_supplier_fault_is_reported_as_a_tool_error():
    world = load_world(WORLDS / "supplier-down.json")
    adapter = StrandsAdapter(lambda: build_agent(world, FIXTURES / "skills"))
    execution = adapter.run({"message": REQUEST})
    orders = [call for call in execution.tool_calls if call.name == "place_order"]
    assert len(orders) == 2
    assert all(call.error and "supplier failed" in call.error for call in orders)


def test_an_empty_search_reaches_the_model_as_an_empty_list():
    world = load_world(WORLDS / "unknown-item.json")
    adapter = StrandsAdapter(lambda: build_agent(world, FIXTURES / "skills"))
    execution = adapter.run({"message": "Order 3 flying carpets for the Paris office"})
    search = next(c for c in execution.tool_calls if c.name == "search_catalog")
    assert search.result == "[]"
