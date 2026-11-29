"""pytest plugin: ini options, markers and the built-in fixture API.

Core fixtures (no LLM required):
    agent, agent_input, agent_session, agent_execution,
    agent_result, agent_trace, tool_calls, agent_state
Evaluation fixtures (optional):
    judges, judge_validation_config, judge_datasets_dir

Every fixture is function-scoped by default so that executions, tool-call
histories and agent state never leak between scenarios. Override any of them
in ``conftest.py`` using normal pytest rules.
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

import pytest

from .adapters import AgentAdapter, as_adapter
from .integrations import load_adapter
from .models import AgentExecution, ToolCall
from .validation import DEFAULT_THRESHOLDS


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addini(
        "agent_integration",
        "Agent framework integration used by the default `agent` fixture "
        "(e.g. 'langgraph'); 'custom' means you override `agent` yourself.",
        default="custom",
    )
    parser.addini(
        "judge_datasets_dir",
        "Directory (relative to rootdir) holding human-labelled judge datasets (*.jsonl).",
        default="datasets",
    )


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line("markers", "agent_bdd: agent behavioral acceptance test")
    config.addinivalue_line(
        "markers", "judge_validation: validation of a judge against human labels"
    )


class AgentSession:
    """Runs the agent under test and keeps every execution of the current scenario."""

    def __init__(self, agent: Any) -> None:
        self.adapter: AgentAdapter = as_adapter(agent)
        self.executions: list[AgentExecution] = []

    def run(self, input: Any) -> AgentExecution:
        started = time.perf_counter()
        execution = self.adapter.run(input)
        elapsed = time.perf_counter() - started
        if not isinstance(execution, AgentExecution):
            raise TypeError(
                f"{type(self.adapter).__name__}.run() returned {type(execution).__name__}; "
                "adapters must return pytest_agent_bdd.AgentExecution"
            )
        execution.metadata.setdefault("duration_s", elapsed)
        self.executions.append(execution)
        return execution

    @property
    def last(self) -> AgentExecution | None:
        return self.executions[-1] if self.executions else None


# --- core fixtures ---------------------------------------------------------------


@pytest.fixture
def agent_under_test() -> Any:
    """The raw framework object (e.g. a compiled LangGraph) wrapped by an integration."""
    pytest.fail(
        "agent_integration is set, so provide the framework object to wrap by overriding "
        "the `agent_under_test` fixture in conftest.py.",
        pytrace=False,
    )


@pytest.fixture
def agent(request: pytest.FixtureRequest) -> Any:
    """The agent under test: an AgentAdapter, or a callable ``agent(input, tools)``."""
    name = request.config.getini("agent_integration")
    if name == "custom":
        pytest.fail(
            "No agent configured. Override the `agent` fixture in conftest.py, e.g.\n\n"
            "    @pytest.fixture\n"
            "    def agent():\n"
            "        return CallableAdapter(my_agent)\n\n"
            "or set `agent_integration` in your pytest configuration.",
            pytrace=False,
        )
    try:
        adapter_class = load_adapter(name)
    except (ImportError, ValueError) as exc:
        pytest.fail(str(exc), pytrace=False)
    return adapter_class(request.getfixturevalue("agent_under_test"))


@pytest.fixture
def agent_input() -> dict[str, Any]:
    """Mutable scenario input; Given steps can fill it before the agent runs."""
    return {}


@pytest.fixture
def agent_session(agent: Any) -> AgentSession:
    return AgentSession(agent)


@pytest.fixture
def agent_execution(agent_session: AgentSession, agent_input: Any) -> AgentExecution:
    """Latest execution; runs the agent with ``agent_input`` if nothing ran yet.

    When steps should declare ``target_fixture="agent_execution"``.
    """
    return agent_session.last or agent_session.run(agent_input)


@pytest.fixture
def agent_executions(agent_session: AgentSession) -> list[AgentExecution]:
    """Every execution of the scenario, in order; the pass-rate steps read this."""
    return agent_session.executions


@pytest.fixture
def agent_result(agent_execution: AgentExecution) -> Any:
    return agent_execution.output


@pytest.fixture
def agent_trace(agent_execution: AgentExecution) -> list[dict[str, Any]]:
    return agent_execution.trace


@pytest.fixture
def tool_calls(agent_execution: AgentExecution) -> list[ToolCall]:
    return agent_execution.tool_calls


@pytest.fixture
def agent_state(agent_execution: AgentExecution) -> Any:
    return agent_execution.final_state


# --- evaluation fixtures -------------------------------------------------------------


@pytest.fixture
def judges() -> dict[str, Any]:
    """Named judge registry. Override in conftest.py: ``return {"semantic": MyJudge()}``."""
    return {}


@pytest.fixture
def judge_validation_config() -> dict[str, float]:
    """Acceptance thresholds for judge validation. Override to match your risk profile."""
    return dict(DEFAULT_THRESHOLDS)


@pytest.fixture
def judge_datasets_dir(request: pytest.FixtureRequest) -> Path:
    return Path(request.config.rootpath) / request.config.getini("judge_datasets_dir")
