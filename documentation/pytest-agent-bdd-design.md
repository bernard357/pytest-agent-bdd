# Architecture and design decisions

__What you need to know.__ A scenario is a short test written in Gherkin, made of steps that start with Given, When or Then. An adapter connects your agent framework to those steps, and a judge scores an answer that a keyword cannot check. The page below describes how the plugin is built: read the [Gherkin workbook](gherkin-workbook.md) and [Getting started](getting-started-guide.md) first if these words are new.

```mermaid
flowchart TD
    F["Gherkin feature files<br/>behavioral contract: WHAT must be true"]
    S["pytest-bdd steps and fixtures<br/>pytest_agent_bdd.steps, pytest_agent_bdd.plugin"]
    C["assertions, judges, validation<br/>HOW it is checked"]
    A["AgentAdapter.run(input)<br/>the only framework boundary"]
    E["AgentExecution<br/>output, tool_calls, trace, state, status, error"]
    CA[CallableAdapter]
    LG[LangGraphAdapter]
    FW["OpenAI Agents, Strands, Pydantic AI, Pi adapters"]
    TP["third-party adapters (entry points)"]
    F --> S --> C --> A --> E
    E --> CA
    E --> LG
    E --> FW
    E --> TP
```

## Where the architecture comes from

The design serves one thesis, argued in the [workbook](pytest-agent-bdd-workbook.md) from the
[Specs constrain generation](https://boringsteps.org/specs-constrain-generation) post: a
behavioral contract is a control outside the system it controls. The three requirements of an
efficient gate shape the decisions below.

- __Enforced by CI__ leads to D1 (a pytest plugin, not another runner), D6 (agent failures
  reported, not raised), D7 (explainable failures), D10 (no state leaking between scenarios)
  and D18 (record and replay, so the gate runs offline on every pull request).
- __Narrow and human-owned__ leads to D2 (Gherkin on pytest-bdd, readable by non-engineers),
  D3 (thin steps), D12 and D13 (judges validated against human labels) and D14 to D16.
- __Independent of the harness__ leads to D4 (one adapter boundary), D5 (a framework-neutral
  execution model), D8 and D9 (explicit, lazily loaded integrations), D17 (one contract suite
  for every adapter) and D19 (no global tracing hook).

## Module map

| Module | Responsibility |
|---|---|
| `models.py` | `ToolCall`, `AgentExecution`, `Judgment` |
| `adapters.py` | `AgentAdapter` protocol, `CallableAdapter`, `ToolRecorder` |
| `assertions.py` | Assertion helpers with diagnostic failure messages |
| `plugin.py` | ini options, markers, built-in fixtures |
| `steps.py` | Built-in Gherkin step library (auto-registered plugin) |
| `contract.py` | `AdapterContract`: reusable test suite for adapter authors |
| `cassettes.py` | Cassette files: saved executions, keyed by input hash, for record and replay |
| `integrations/` | Lazy loading, dependency detection, entry-point discovery |
| `integrations/langgraph.py` | LangGraph adapter, node-level trace from streamed updates |
| `integrations/openai_agents.py` | OpenAI Agents SDK adapter, from the run items |
| `integrations/strands.py` | Strands Agents adapter, from the conversation messages |
| `integrations/pydantic_ai.py` | Pydantic AI adapter, from the run messages |
| `integrations/pi.py` | Pi adapter, from the `pi --mode json` event stream |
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

**D17 — One contract suite for every adapter.** `AdapterContract` checks only what every
framework can satisfy: a completed run, a failure reported through `status` and `error`
instead of an exception, and tool calls normalized to `ToolCall`. Framework-specific
expectations stay in each adapter's own tests, so a third-party adapter gets the same bar
without inheriting ours.
**D18 — Record and replay around the adapter, not inside it.** `AgentSession` records and
replays whole `AgentExecution` objects in cassettes, so no adapter and no framework needs to
know about it, and nothing is patched at the HTTP level. A cassette is one JSON file per
scenario, with executions keyed by a hash of the input and replayed in recorded order. The
price is that every value an adapter returns must be JSON-safe.
**D19 — Each integration reads tool calls from the most stable record the framework exposes.**
Nothing global is configured: no tracing processor, no hook.

__LangGraph__

- Source of tool calls: `AIMessage.tool_calls` and `ToolMessage` from streamed values
- Pairing key: call id

__OpenAI Agents SDK__

- Source of tool calls: `RunResult.new_items` (run items)
- Pairing key: call id

__Strands Agents__

- Source of tool calls: `toolUse` and `toolResult` blocks of the added messages
- Pairing key: `toolUseId`

__Pydantic AI__

- Source of tool calls: `ToolCallPart` and `ToolReturnPart` of the added messages
- Pairing key: `tool_call_id`

__Pi__

- Source of tool calls: `tool_execution_*` events of the JSON event stream
- Pairing key: `toolCallId`

## Next steps
- Async agents: `arun()` on the adapter protocol, or a sync wrapper?
- Multi-turn conversations: a `Conversation` fixture, or repeated `When I ask` steps feeding
  state forward?
- Trace format: adopt OpenTelemetry GenAI semantic conventions for `trace` events?
- Hard gates vs warnings vs informational metrics in validation reports.
- Multi-dimension judgments (correctness, adherence, completeness, tool use, safety).
