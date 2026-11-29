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
from .cassettes import Cassette, CassetteError, cassette_path
from .integrations import load_adapter
from .models import AgentExecution, ToolCall
from .validation import DEFAULT_THRESHOLDS

SCENARIO_KEY = pytest.StashKey[tuple[str, str]]()

RECORD_MODES = ("none", "new", "all")


def pytest_addoption(parser: pytest.Parser) -> None:
    group = parser.getgroup("agent-bdd", "Agent behavioral tests")
    group.addoption(
        "--agent-record",
        choices=RECORD_MODES,
        default="none",
        help="Save agent executions to cassettes: 'new' records the inputs that have no "
        "recording yet, 'all' records every run again (default: none).",
    )
    group.addoption(
        "--agent-replay",
        action="store_true",
        default=False,
        help="Replay agent executions from cassettes and never call the agent.",
    )
    parser.addini(
        "agent_cassette_dir",
        "Folder of the cassettes, relative to the folder of the test file.",
        default="cassettes",
    )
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
    if config.getoption("agent_replay") and config.getoption("agent_record") != "none":
        raise pytest.UsageError(
            "--agent-replay cannot be combined with --agent-record=new or --agent-record=all"
        )
    config.addinivalue_line("markers", "agent_bdd: agent behavioral acceptance test")
    config.addinivalue_line(
        "markers", "judge_validation: validation of a judge against human labels"
    )


def pytest_bdd_before_scenario(request: pytest.FixtureRequest, feature: Any, scenario: Any) -> None:
    """Remember the Gherkin names that locate the cassette of the scenario."""
    feature_name = feature.name or Path(feature.filename).stem
    request.node.stash[SCENARIO_KEY] = (feature_name, scenario.name)


class AgentSession:
    """Runs the agent under test and keeps every execution of the current scenario.

    With a ``cassette`` the session records or replays: ``mode`` is ``"replay"`` (never call
    the agent), ``"new"`` (replay known inputs, record the others) or ``"all"`` (record every
    run). ``label`` names the test in the messages.
    """

    def __init__(
        self,
        agent: Any,
        cassette: Cassette | None = None,
        mode: str = "none",
        label: str = "",
    ) -> None:
        self.adapter: AgentAdapter | None = None if agent is None else as_adapter(agent)
        self.executions: list[AgentExecution] = []
        self.cassette = cassette
        self.mode = mode if cassette is not None else "none"
        self.label = label

    def run(self, input: Any) -> AgentExecution:
        execution = self._replayed(input) if self.mode in ("replay", "new") else None
        if execution is None:
            execution = self._run_live(input)
            if self.mode in ("new", "all"):
                self._record(input, execution)
        self.executions.append(execution)
        return execution

    def _replayed(self, input: Any) -> AgentExecution | None:
        assert self.cassette is not None
        execution = self.cassette.next_for(input)
        if execution is None and self.mode == "replay":
            if not self.cassette.entries:
                problem = f"No cassette for this scenario at {self.cassette.path}."
            else:
                problem = f"The cassette {self.cassette.path} has no recording for this input."
            pytest.fail(
                f"{problem} Record it with: pytest {self.label} --agent-record=new",
                pytrace=False,
            )
        return execution

    def _run_live(self, input: Any) -> AgentExecution:
        assert self.adapter is not None
        started = time.perf_counter()
        execution = self.adapter.run(input)
        elapsed = time.perf_counter() - started
        if not isinstance(execution, AgentExecution):
            raise TypeError(
                f"{type(self.adapter).__name__}.run() returned {type(execution).__name__}; "
                "adapters must return pytest_agent_bdd.AgentExecution"
            )
        execution.metadata.setdefault("duration_s", elapsed)
        return execution

    def _record(self, input: Any, execution: AgentExecution) -> None:
        assert self.cassette is not None
        problem = ""
        try:
            self.cassette.add(input, execution)
            self.cassette.save()
        except CassetteError as exc:
            problem = str(exc)
        if problem:
            pytest.fail(problem, pytrace=False)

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


def _cassette_for(request: pytest.FixtureRequest) -> Cassette | None:
    """The cassette of the running scenario, or None when recording is off."""
    replay = request.config.getoption("agent_replay")
    record = request.config.getoption("agent_record")
    if not replay and record == "none":
        return None
    names = request.node.stash.get(SCENARIO_KEY, None)
    if names is None:  # plain pytest test: use the module and the test names
        names = (request.node.path.stem, request.node.originalname or request.node.name)
    base = Path(request.node.path).parent / request.config.getini("agent_cassette_dir")
    path = cassette_path(base, *names)
    if replay:
        loaded = Cassette.load(path)
    elif record == "new":
        loaded = Cassette.load(path)
    else:
        loaded = None
    return loaded or Cassette(path)


@pytest.fixture
def agent_session(request: pytest.FixtureRequest) -> AgentSession:
    """Runs the agent; records or replays the runs when a cassette option is given."""
    cassette = _cassette_for(request)
    if request.config.getoption("agent_replay"):
        # Replay never calls the agent, so do not build it (it may need credentials).
        return AgentSession(None, cassette, "replay", request.node.nodeid)
    mode = request.config.getoption("agent_record")
    return AgentSession(request.getfixturevalue("agent"), cassette, mode, request.node.nodeid)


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
