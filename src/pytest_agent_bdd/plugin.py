"""pytest plugin: ini options, markers and the built-in fixture API.

Core fixtures (no LLM required):
    agent, agent_input, agent_session, agent_execution,
    agent_result, agent_trace, tool_calls, agent_state
Recording fixtures:
    scenario_cassette, recording_metadata
Evaluation fixtures (optional):
    judges, judge_session, recorded_judge, judge_validation_config, judge_datasets_dir

Every fixture is function-scoped by default so that executions, tool-call
histories and agent state never leak between scenarios. Override any of them
in ``conftest.py`` using normal pytest rules.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from .adapters import AgentAdapter, as_adapter
from .cassettes import Cassette, CassetteError, cassette_path, verdict_key
from .integrations import load_adapter
from .judges import Judge, check_judgment, get_judge
from .models import AgentExecution, Judgment, ToolCall
from .validation import DEFAULT_THRESHOLDS

SCENARIO_KEY = pytest.StashKey[tuple[str, str]]()

RECORD_MODES = ("new", "all")


def pytest_addoption(parser: pytest.Parser) -> None:
    group = parser.getgroup("agent-bdd", "Agent behavioral tests")
    group.addoption(
        "--agent-record",
        nargs="?",
        const="new",
        choices=RECORD_MODES,
        default=None,
        help="Save what runs live to cassettes. Alone, or as 'new', it records what has no "
        "recording yet; 'all' records everything that runs live again. "
        "Without the option nothing is saved.",
    )
    group.addoption(
        "--agent-replay",
        action="store_true",
        default=False,
        help="Replay agent runs and judge verdicts from cassettes and never call them.",
    )
    group.addoption(
        "--agent-replay-runs",
        action="store_true",
        default=False,
        help="Replay agent runs from cassettes and never call the agent; judges run live.",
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
    if config.getoption("agent_replay") and config.getoption("agent_record"):
        raise pytest.UsageError(
            "--agent-replay cannot be combined with --agent-record, because nothing runs "
            "live. Use --agent-replay-runs with --agent-record to record verdicts only."
        )
    config.addinivalue_line("markers", "agent_bdd: agent behavioral contract")
    config.addinivalue_line(
        "markers", "requirement(spec, *ids): the FR-xxx ids of specs/<spec>/ that a test checks"
    )
    config.addinivalue_line(
        "markers", "judge_validation: validation of a judge against human labels"
    )


def pytest_bdd_before_scenario(request: pytest.FixtureRequest, feature: Any, scenario: Any) -> None:
    """Remember the Gherkin names that locate the cassette of the scenario."""
    feature_name = feature.name or Path(feature.filename).stem
    request.node.stash[SCENARIO_KEY] = (feature_name, scenario.name)


def _with_advice(problem: str, cassette: Cassette, label: str) -> str:
    """``problem``, how the cassette was recorded, and the command that records it again."""
    parts = [problem, cassette.describe(), f"Record it with: pytest {label} --agent-record"]
    return " ".join(part for part in parts if part)


class AgentSession:
    """Runs the agent under test and keeps every execution of the current scenario.

    With a ``cassette`` the session records or replays: ``mode`` is ``"replay"`` (never call
    the agent), ``"new"`` (replay known inputs, record the others) or ``"all"`` (record every
    run). ``label`` names the test in the messages, and ``metadata`` is stored in the
    cassette when it is saved.
    """

    def __init__(
        self,
        agent: Any,
        cassette: Cassette | None = None,
        mode: str = "none",
        label: str = "",
        metadata: dict[str, Any] | None = None,
    ) -> None:
        self.adapter: AgentAdapter | None = None if agent is None else as_adapter(agent)
        self.executions: list[AgentExecution] = []
        self.cassette = cassette
        self.mode = mode if cassette is not None else "none"
        self.label = label
        self.metadata = metadata or {}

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
            pytest.fail(_with_advice(problem, self.cassette, self.label), pytrace=False)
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
            self.cassette.stamp(self.metadata)
            self.cassette.save()
        except CassetteError as exc:
            problem = str(exc)
        if problem:
            pytest.fail(problem, pytrace=False)

    @property
    def last(self) -> AgentExecution | None:
        return self.executions[-1] if self.executions else None


class RecordedJudge:
    """A judge reached through a ``JudgeSession``: same ``evaluate`` contract as any judge.

    Validation and robustness code takes it where it takes a judge, so their calls are
    recorded and replayed with the verdicts of the built-in steps.
    """

    def __init__(self, name: str, session: JudgeSession) -> None:
        self.name = name
        self._session = session

    def evaluate(
        self,
        *,
        input: str,
        actual: str,
        expected: str,
        context: dict[str, Any] | None = None,
    ) -> Judgment:
        return self._session.evaluate(self.name, input, actual, expected, context)

    @property
    def version(self) -> str:
        """The version of the live judge; it is not known when verdicts are replayed."""
        live = self._session.live_judge(self.name)
        return str(getattr(live, "version", "unversioned"))


class JudgeSession:
    """Calls judges, and records or replays their verdicts in the cassette of the test.

    ``mode`` is as for ``AgentSession``. ``judges`` is called only when a judge has to run
    live, so a replayed scenario never builds a judge that needs credentials.
    """

    def __init__(
        self,
        judges: Callable[[], dict[str, Any]],
        cassette: Cassette | None = None,
        mode: str = "none",
        label: str = "",
        metadata: dict[str, Any] | None = None,
    ) -> None:
        self._judges = judges
        self.cassette = cassette
        self.mode = mode if cassette is not None else "none"
        self.label = label
        self.metadata = metadata or {}
        if self.cassette is not None and self.mode == "all":
            self.cassette.clear_verdicts()

    def judge(self, name: str) -> RecordedJudge:
        """The judge ``name``, as a judge whose verdicts are recorded or replayed."""
        if self.mode != "replay":
            get_judge(self._judges(), name)  # fail early on an unknown name
        return RecordedJudge(name, self)

    def live_judge(self, name: str) -> Judge | None:
        if self.mode == "replay":
            return None
        return get_judge(self._judges(), name)

    def evaluate(
        self,
        name: str,
        input: str,
        actual: str,
        expected: str,
        context: dict[str, Any] | None = None,
    ) -> Judgment:
        key = verdict_key(name, input, actual, expected, context)
        if self.cassette is not None and self.mode in ("replay", "new"):
            recorded = self.cassette.next_verdict(key)
            if recorded is not None:
                return recorded
            if self.mode == "replay":
                self._missing(name)
        judge = get_judge(self._judges(), name)
        judgment = check_judgment(
            judge.evaluate(input=input, actual=actual, expected=expected, context=context),
            name,
        )
        if self.cassette is not None and self.mode in ("new", "all"):
            self._record(key, judgment)
        return judgment

    def _missing(self, name: str) -> None:
        assert self.cassette is not None
        if self.cassette.path.exists():
            problem = (
                f"The cassette {self.cassette.path} has no verdict of judge '{name}' "
                "for this evaluation."
            )
        else:
            problem = f"No cassette for this scenario at {self.cassette.path}."
        pytest.fail(_with_advice(problem, self.cassette, self.label), pytrace=False)

    def _record(self, key: str, judgment: Judgment) -> None:
        assert self.cassette is not None
        problem = ""
        try:
            self.cassette.add_verdict(key, judgment)
            self.cassette.stamp(self.metadata)
            self.cassette.save()
        except CassetteError as exc:
            problem = str(exc)
        if problem:
            pytest.fail(problem, pytrace=False)


def _modes(config: pytest.Config) -> tuple[str, str]:
    """The modes of the agent session and of the judge session, from the options."""
    record = config.getoption("agent_record") or "none"
    if config.getoption("agent_replay"):
        return "replay", "replay"
    if config.getoption("agent_replay_runs"):
        return "replay", record
    return record, record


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
def recording_metadata() -> dict[str, Any]:
    """What to store in the ``metadata`` of a cassette, e.g. ``{"model": "<model id>"}``.

    Override in conftest.py. The recording date is added by the plugin.
    """
    return {}


@pytest.fixture
def scenario_cassette(request: pytest.FixtureRequest) -> Cassette | None:
    """The cassette of the running test, or None when recording and replay are off."""
    agent_mode, judge_mode = _modes(request.config)
    if agent_mode == "none" and judge_mode == "none":
        return None
    names = request.node.stash.get(SCENARIO_KEY, None)
    if names is None:  # plain pytest test: use the module and the test names
        names = (request.node.path.stem, request.node.originalname or request.node.name)
    callspec = getattr(request.node, "callspec", None)
    parameters = callspec.id if callspec is not None else None
    base = Path(request.node.path).parent / request.config.getini("agent_cassette_dir")
    path = cassette_path(base, *names, parameters=parameters)
    keeps_recordings = "replay" in (agent_mode, judge_mode) or "new" in (agent_mode, judge_mode)
    loaded = Cassette.load(path) if keeps_recordings else None
    return loaded or Cassette(path)


@pytest.fixture
def agent_session(
    request: pytest.FixtureRequest,
    scenario_cassette: Cassette | None,
    recording_metadata: dict[str, Any],
) -> AgentSession:
    """Runs the agent; records or replays the runs when a cassette option is given."""
    mode, _ = _modes(request.config)
    if mode == "replay":
        # Replay never calls the agent, so do not build it (it may need credentials).
        return AgentSession(None, scenario_cassette, mode, request.node.nodeid, recording_metadata)
    return AgentSession(
        request.getfixturevalue("agent"),
        scenario_cassette,
        mode,
        request.node.nodeid,
        recording_metadata,
    )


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
def judge_session(
    request: pytest.FixtureRequest,
    scenario_cassette: Cassette | None,
    recording_metadata: dict[str, Any],
) -> JudgeSession:
    """Calls judges; records or replays their verdicts when a cassette option is given."""
    _, mode = _modes(request.config)
    return JudgeSession(
        lambda: request.getfixturevalue("judges"),
        scenario_cassette,
        mode,
        request.node.nodeid,
        recording_metadata,
    )


@pytest.fixture
def recorded_judge(judge_session: JudgeSession) -> Callable[[str], RecordedJudge]:
    """``recorded_judge(name)``: a registered judge whose verdicts are recorded and replayed.

    Domain steps that call a judge should get it here, not from ``judges``.
    """
    return judge_session.judge


@pytest.fixture
def judge_validation_config() -> dict[str, float]:
    """Acceptance thresholds for judge validation. Override to match your risk profile."""
    return dict(DEFAULT_THRESHOLDS)


@pytest.fixture
def judge_datasets_dir(request: pytest.FixtureRequest) -> Path:
    return Path(request.config.rootpath) / request.config.getini("judge_datasets_dir")
