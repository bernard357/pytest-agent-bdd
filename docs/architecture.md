# Architecture and design decisions

```mermaid
flowchart TD
    F["Gherkin feature files<br/>behavioral contract: WHAT must be true"]
    S["pytest-bdd steps and fixtures<br/>pytest_agent_bdd.steps, pytest_agent_bdd.plugin"]
    C["assertions, judges, validation<br/>HOW it is checked"]
    A["AgentAdapter.run(input)<br/>the only framework boundary"]
    E["AgentExecution<br/>output, tool_calls, trace, state, status, error"]
    CA[CallableAdapter]
    LG[LangGraphAdapter]
    TP["third-party adapters (entry points)"]
    F --> S --> C --> A --> E
    E --> CA
    E --> LG
    E --> TP
```

## Module map

| Module | Responsibility |
|---|---|
| `models.py` | `ToolCall`, `AgentExecution`, `Judgment` |
| `adapters.py` | `AgentAdapter` protocol, `CallableAdapter`, `ToolRecorder` |
| `assertions.py` | Assertion helpers with diagnostic failure messages |
| `plugin.py` | ini options, markers, built-in fixtures |
| `steps.py` | Built-in Gherkin step library (auto-registered plugin) |
| `integrations/` | Lazy loading, dependency detection, entry-point discovery, LangGraph |
| `judges/` | `Judge` protocol, registry lookup, judge contract checks |
| `validation/` | Datasets, metrics, reports, robustness tests |

## Decisions

**D1 — pytest plugin, not a standalone framework.** `pip install` and `pytest`; no separate
runner, engine or proprietary format. Agent tests live next to existing tests.

**D2 — pytest-bdd rather than a custom Gherkin interpreter.** Reuse fixtures, parametrization
(Scenario Outline), tags as markers and test discovery; spend effort on evaluation semantics.

**D3 — Thin steps.** Steps state acceptance criteria and delegate to assertions, judges and
validation code. Gherkin never implements statistics.

**D4 — Adapter as the only abstraction boundary.** `run(input) -> AgentExecution`. The core
never imports a framework. Normalize behavior (output, tool calls, errors, status), not every
internal detail; keep framework specifics in `metadata`. Universal trace capture is not
promised.

**D5 — Agent vs execution.** `agent` is the definition; `agent_execution` is one run.
Derived fixtures (`agent_result`, `tool_calls`, `agent_trace`, `agent_state`) read from the
execution.

**D6 — Agent failures are not assertion failures.** Adapters report failures via
`status`/`error`; assertions raise `AgentExecutionError` ("did not complete") rather than a
misleading behavioral `AgentBehaviorError`.

**D7 — Failure explainability from day one.** Every behavioral failure prints the expectation,
the output, ordered tool calls with arguments and a trace excerpt.

**D8 — Explicit adapter selection first.** Override `agent` in `conftest.py`, or set
`agent_integration` and provide `agent_under_test`. Automatic detection of agent types is
deferred: it is ambiguous with wrapped agents.

**D9 — Integrations as extras, loaded lazily.** One package with extras for the MVP; split
into separate packages when integrations get their own maintainers or release cycles. Four
separate responsibilities: dependency detection (`find_spec`), integration discovery
(built-in table + `pytest_agent_bdd.integrations` entry points), integration selection (ini
option / fixture), agent initialization (`agent_under_test`).

**D10 — Function-scoped fixtures.** No execution, tool-call history or state leaks between
scenarios. Stateless, expensive judge clients may be session-scoped by the user.

**D11 — LLM-as-a-judge is optional.** Deterministic assertions are the baseline. Judges are any
object with `evaluate(*, input, actual, expected, context) -> Judgment`, registered by name in
the `judges` fixture — no provider lock-in.

**D12 — Judge contract ≠ judge quality.** Contract checks (types, score/confidence in [0, 1],
non-empty reason, exceptions wrapped) run on every judgment. Quality is measured separately,
against human labels.

**D13 — Independent gold labels.** Validation datasets are human-labelled JSONL; never produced
by the judge under test. Reports carry judge version and a dataset content hash so regressions
are detectable in CI.

**D14 — No accuracy without context.** Reports include confusion matrix, precision, recall, F1,
false-positive/negative rates, Cohen's kappa, per-category results and class-imbalance warnings
(an always-PASS judge scores 95% on a 95%-PASS dataset).

**D15 — Robustness is relative to the judge's own baseline.** Prompt-injection tests perturb
only the human-FAIL cases the judge already rejects, so ordinary misjudgments are not counted
twice. Consistency is not accuracy: repeatability is reported separately.

**D16 — Configurable, illustrative thresholds.** `judge_validation_config` defaults are
placeholders; set them from the cost of false acceptance vs false rejection.

## Open questions

- Async agents: `arun()` on the adapter protocol, or a sync wrapper?
- Multi-turn conversations: a `Conversation` fixture, or repeated `When I ask` steps feeding
  state forward?
- Trace format: adopt OpenTelemetry GenAI semantic conventions for `trace` events?
- Hard gates vs warnings vs informational metrics in validation reports.
- Multi-dimension judgments (correctness, adherence, completeness, tool use, safety).
