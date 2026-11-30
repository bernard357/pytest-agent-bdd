"""Tests of the tool entry point, the scripted server and the run, specific to the Pi puppet."""

import json
import subprocess
import sys
from pathlib import Path

import pytest
from pi_puppet.agent import EXTENSION, ISOLATION, build_agent
from pi_puppet.brain import MODEL_ID, history, respond
from pi_puppet.tools import SKILLS_VARIABLE, WORLD_VARIABLE, main, run_tool
from puppet_tools import ToolFault

from conftest import PI

PUPPET = Path(__file__).resolve().parents[3] / "fixtures" / "puppet"
WORLDS = PUPPET / "worlds"
SKILLS = PUPPET / "skills"
REQUEST = "Order 3 ergonomic chairs for the Paris office"


# The tool entry point


def test_a_tool_returns_json_text():
    result = json.loads(
        run_tool(
            "check_budget", {"cost_center": "Paris", "amount": 360}, WORLDS / "happy.json", SKILLS
        )
    )
    assert result == {"remaining": 5000, "sufficient": True}


def test_a_skill_is_returned_as_it_is():
    text = run_tool("load_skill", {"name": "purchase-request"}, WORLDS / "happy.json", SKILLS)
    assert text.startswith("---")


def test_a_supplier_fault_raises():
    with pytest.raises(ToolFault, match="supplier"):
        run_tool(
            "place_order",
            {"sku": "CH-100", "quantity": 3, "cost_center": "Paris"},
            WORLDS / "supplier-down.json",
            SKILLS,
        )


def test_an_unknown_tool_is_refused():
    with pytest.raises(ValueError, match="Unknown tool"):
        run_tool("delete_everything", {}, WORLDS / "happy.json", SKILLS)


@pytest.fixture
def world_env(monkeypatch):
    def use(world):
        monkeypatch.setenv(WORLD_VARIABLE, str(WORLDS / f"{world}.json"))
        monkeypatch.setenv(SKILLS_VARIABLE, str(SKILLS))

    return use


def test_main_prints_the_result(world_env, capsys):
    world_env("happy")
    assert main(["search_catalog", '{"query": "ergonomic chair"}']) == 0
    assert json.loads(capsys.readouterr().out)[0]["sku"] == "CH-100"


def test_main_reports_a_fault_with_exit_code_1(world_env, capsys):
    world_env("supplier-down")
    arguments = '{"sku": "CH-100", "quantity": 3, "cost_center": "Paris"}'
    assert main(["place_order", arguments]) == 1
    assert "supplier" in capsys.readouterr().err


def test_main_refuses_bad_arguments(world_env, capsys):
    world_env("happy")
    assert main(["check_budget", '{"office": "Paris"}']) == 2
    assert "Invalid call of check_budget" in capsys.readouterr().err


def test_main_needs_the_world(monkeypatch, capsys):
    monkeypatch.delenv(WORLD_VARIABLE, raising=False)
    assert main(["search_catalog", "{}"]) == 2
    assert WORLD_VARIABLE in capsys.readouterr().err


def test_the_module_runs_as_a_program():
    # The command line that the extension runs, with the environment that the agent sets.
    agent = build_agent(WORLDS / "happy.json", SKILLS, Path("unused"), "bedrock", "any")
    result = subprocess.run(
        [sys.executable, "-m", "pi_puppet.tools", "load_skill", '{"name": "purchase-request"}'],
        env=agent.env,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    assert result.stderr == ""
    assert "purchase-request" in result.stdout


# The scripted server


def _tool_turn(call_id: str, name: str, content: str) -> list[dict]:
    call = {"id": call_id, "type": "function", "function": {"name": name, "arguments": "{}"}}
    return [
        {"role": "assistant", "content": None, "tool_calls": [call]},
        {"role": "tool", "tool_call_id": call_id, "content": content},
    ]


def test_history_reads_the_request_and_the_tool_results():
    messages = [
        {"role": "system", "content": "You are a purchasing assistant."},
        {"role": "user", "content": [{"type": "text", "text": REQUEST}]},
        *_tool_turn("call-1", "load_skill", "the skill"),
        *_tool_turn("call-2", "search_catalog", "[]"),
    ]
    prompt, returns, failed_orders, calls = history(messages)
    assert prompt == REQUEST
    assert returns == [("load_skill", "the skill"), ("search_catalog", [])]
    assert (failed_orders, calls) == (0, 2)


def test_an_order_without_reference_is_a_failed_order():
    messages = [
        {"role": "user", "content": REQUEST},
        *_tool_turn("call-1", "place_order", "The supplier failed: supplier_unavailable"),
        *_tool_turn("call-2", "place_order", '{"order_reference": "PO-0001"}'),
    ]
    _, returns, failed_orders, _ = history(messages)
    assert failed_orders == 1
    assert returns == [("place_order", {"order_reference": "PO-0001"})]


def test_the_first_turn_loads_the_skill():
    chunks = respond({"messages": [{"role": "user", "content": REQUEST}]})
    call = chunks[0]["choices"][0]["delta"]["tool_calls"][0]
    assert call["id"] == "call-1"
    assert call["function"]["name"] == "load_skill"
    assert json.loads(call["function"]["arguments"]) == {"name": "purchase-request"}
    assert chunks[1]["choices"][0]["finish_reason"] == "tool_calls"
    assert chunks[2]["usage"]["total_tokens"] > 0
    assert chunks[0]["model"] == MODEL_ID


def test_an_unclear_request_gets_an_answer():
    chunks = respond({"messages": [{"role": "user", "content": "Hello"}]})
    assert "what to order" in chunks[0]["choices"][0]["delta"]["content"]
    assert chunks[1]["choices"][0]["finish_reason"] == "stop"


# The run


def test_the_run_is_isolated(tmp_path):
    agent = build_agent(WORLDS / "happy.json", SKILLS, tmp_path, "scripted", base_url="http://x/v1")
    assert agent.cwd == tmp_path / "work"
    assert agent.agent_dir == tmp_path / "agent"
    assert (tmp_path / "agent" / "models.json").is_file()
    assert agent.extensions == [EXTENSION]
    assert agent.extra_args == ISOLATION
    assert agent.skills == []
    assert agent.approve is False


@pytest.mark.slow
@pytest.mark.skipif(PI is None, reason="the pi program is not installed")
def test_a_tool_fault_is_a_failed_tool_call(agent, puppet_world, puppet_model):
    if puppet_model != "scripted":
        pytest.skip("checked on the scripted model only")
    puppet_world["name"] = "supplier-down"
    execution = agent.run({"message": REQUEST})
    orders = [call for call in execution.tool_calls if call.name == "place_order"]
    assert [call.error for call in orders] == ["The supplier failed: supplier_unavailable"] * 2
    assert "try again later" in execution.output
