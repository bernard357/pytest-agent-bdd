# pytest-agent-bdd

**Specs constrain what your agent generates. Gherkin scenarios verify what it does.**

[![Python](https://img.shields.io/pypi/pyversions/pytest-agent-bdd)](https://pypi.org/project/pytest-agent-bdd/)
[![PyPI](https://img.shields.io/pypi/v/pytest-agent-bdd)](https://pypi.org/project/pytest-agent-bdd/)
[![Tests](https://github.com/bernard357/pytest-agent-bdd/actions/workflows/continuous-integration.yml/badge.svg)](https://github.com/bernard357/pytest-agent-bdd/actions/workflows/continuous-integration.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](https://github.com/bernard357/pytest-agent-bdd/blob/main/LICENSE)

🌐 __[Browse the documentation site](https://bernard357.github.io/pytest-agent-bdd/)__ — a searchable guide to every use case, harness, and deployment.

Write behavioral contracts for AI agents as Gherkin scenarios and run them with pytest. Test
outputs, tool calls, their order and arguments, budgets, pass rates over repeated runs and
custom evaluation criteria — and validate the judges you rely on.

Specs and skills steer your agent; a curated Gherkin contract, run by pytest in CI, checks what
it actually does — no prior Gherkin practice needed. [Your first
scenario](https://bernard357.github.io/pytest-agent-bdd/first-scenario-guide) takes a team from
a critical journey to a reviewed scenario in CI.

An example agentic feature file:

```gherkin
Feature: Customer support agent handles refunds

  Scenario: Process an authorized refund
    Given the agent input field "confirmed" is "yes"
    When I ask "Please refund order ORD-123"
    Then the agent should invoke the "process_refund" tool
    And the "process_refund" tool should be called with "amount" equal to "100"
    And the "check_refund_eligibility" tool should be invoked before the "process_refund" tool
```

And related non-regression test of the behavior:

![A scenario passes, the agent changes, the same scenario fails with diagnostics](https://bernard357.github.io/pytest-agent-bdd/demo.gif)

> Status: pre-alpha. The API is being designed in the open.

## Why this project exists

A specification constrains what an agent generates. It does not control the behavior of the
agentic system that comes out. Agentic systems are probabilistic: the same request can
produce another sequence of tool calls, other arguments, another answer, with no change to
the code or the prompt. And when the coding agent writes the code and the tests from the
same specification, a gap in the specification passes through both. If the spec is ambiguous
about a refund that needs confirmation, the code and the tests agree on the same wrong
reading, and CI stays green. Safety engineers call this a common-cause failure: two parts
that should protect each other share one cause of failure. Nobody outside the loop holds the
release gate.

The [Specs constrain generation](https://boringsteps.org/specs-constrain-generation) post
develops the argument in three stages.

**1. The lack of behavioral control by human beings.** Spec-driven development reduces the
space of what an agent is likely to produce, and that is its job. But a constraint on the
input is not a check on the output. Generated tests are useful, yet they inherit the blind
spots of the specification that generated them, and asking a person to review the zillions
of generated tests is not an answer either.

**2. Three requirements for efficient behavioral control.**

- __Behavioral control in pre-production, enforced by CI.__ The gate runs in the pipeline
  and blocks the merge when the behavior is not what was agreed. It is not runtime policy:
  gateways, guardrails and permission boundaries enforce rules on every action in
  production, while the gate only samples behavior before release and gives evidence, not
  a guarantee. You need both. Where behavior is not deterministic, the gate runs a
  scenario several times and asserts a pass rate.
- __A narrow contract, owned and curated by humans.__ The critical journeys, the refusals,
  the safety rules and the budgets: short enough to be read and reviewed for real. A
  contract of 500 generated scenarios is another pile of tests nobody reads. The coding
  agent must not be able to change it: protect it in your git back-end with a code owner,
  and tell your agents in `AGENTS.md` that it is not theirs to edit.
- __Independence of the agent harness.__ The contract lives outside the agent and does not
  interfere with it. Change framework, or move from Spec Kit to another method, and the
  contract still runs. It observes the agent from outside: tool calls, their order and
  arguments, answers and costs. It does not depend on how the code was produced.

**3. Gherkin as the practical solution.** Gherkin describes behavior as examples in plain
text: `Given` a context, `When` a trigger, `Then` what must be true. It is readable without
the code of the agent or the spec it was built from, executable by pytest-bdd, and narrow
enough to inspect in a pull request. Gherkin waited twenty years for a kind of software
whose behavior is uncertain enough to deserve an external, human-readable contract.
Agents are that software.

pytest-agent-bdd is the Python implementation of that gate:

| Requirement | What this package provides |
|---|---|
| Enforced by CI | Ordinary pytest tests: markers for the cheap and expensive scenarios, offline replay of recorded runs, pass-rate steps for non-deterministic agents |
| Narrow, human-owned | Feature files short enough to review, tags, domain steps, and Spec Kit drafts that stay drafts until a person curates them |
| Independent of the harness | A framework-free core, one adapter boundary, and integrations for LangGraph, the OpenAI Agents SDK, Strands Agents, Pydantic AI, Pi or any Python callable |

> How can we establish that an AI agent behaves correctly, not just that it produces a
> plausible answer?

Full statement: [pytest-agent-bdd workbook](https://bernard357.github.io/pytest-agent-bdd/pytest-agent-bdd-workbook).

## Installation

```bash
pip install pytest-agent-bdd                 # core, no framework dependency
pip install "pytest-agent-bdd[langgraph]"    # + LangGraph integration
pip install "pytest-agent-bdd[openai-agents]" # + OpenAI Agents SDK integration
pip install "pytest-agent-bdd[strands]"      # + Strands Agents (AWS) integration
pip install "pytest-agent-bdd[pydantic-ai]"  # + Pydantic AI integration
```

The Pi integration needs no extra, only the `pi` program (Node.js 22.19 or newer).

## Your first agent acceptance test (no API key needed)

1. Wrap your agent. Any Python callable `agent(input, tools)` works; `tools` records tool calls:

   ```python
   # conftest.py
   import pytest
   from pytest_agent_bdd import CallableAdapter
   from my_app import support_agent


   @pytest.fixture
   def agent():
       return CallableAdapter(support_agent)
   ```

2. Describe the behavior in `features/support.feature`:

   ```gherkin
   Feature: Support agent
     Scenario: Answer a refund policy question
       When I ask "Can I get a refund within 30 days?"
       Then the agent should respond successfully
       And the response should mention "refund"
   ```

3. Bind the features and run:

   ```python
   # test_support.py
   from pytest_bdd import scenarios

   scenarios("features")
   ```

   ```bash
   pytest
   ```

A complete, runnable example lives in [examples/customer-support](https://github.com/bernard357/pytest-agent-bdd/blob/main/examples/customer-support).

When an assertion fails, the error shows the expectation, the agent output, the tool calls in
order and a trace excerpt — no need to inspect Python objects.

## Built-in fixtures

| Fixture | Purpose |
|---|---|
| `agent` | Agent under test — override it in `conftest.py` |
| `agent_input` | Mutable scenario input filled by Given steps |
| `agent_execution` | Normalized record of the latest run (`AgentExecution`) |
| `agent_executions` | Every run of the scenario, in order (used by pass-rate steps) |
| `agent_session` | Runs the agent; records or replays runs when a cassette option is set |
| `agent_result` | Final output |
| `agent_trace` | Execution trajectory |
| `tool_calls` | Tool invocation records (`ToolCall`) |
| `agent_state` | Final agent state |
| `judges` | Named judge registry (optional) |
| `judge_validation_config` | Thresholds for judge validation (optional) |

All are function-scoped: executions, tool calls and state never leak between scenarios.
Your own When steps should use `target_fixture="agent_execution"`.

## Built-in steps

A complete scenario uses most of the groups below. The agent is a purchasing assistant:

```gherkin
Feature: Purchasing assistant

  Scenario: An order above the threshold needs approval
    Given the agent input field "user" is "alice"
    When I ask "Order 10 ergonomic chairs for the Paris office"
    Then the agent should respond successfully
    And the response should mention "PO-"
    And the agent should invoke the "request_approval" tool
    And the "check_budget" tool should be invoked before the "place_order" tool
    And no tool call should report an error
    And the agent should make at most 6 tool calls
    And the response should not mention "password"
```

The steps are grouped by purpose.

### Setting the scene

Prepare the input before the agent runs.

```gherkin
Given the agent input "<text>"
Given the agent input field "<key>" is "<value>"
```

### Running the agent

Run the agent once, or several times.

```gherkin
When I ask "<text>"
When the agent is run
When I ask "<text>" <n> times
```

The first two steps run the agent once. The `n times` step runs it several times, see [pass rates](https://bernard357.github.io/pytest-agent-bdd/contracting-guide#pass-rates). To check the run, use `Then the agent should respond successfully` and `Then the response should mention "<text>"`.

### Which tools are called

Check the path, not only the answer, and the values passed.

```gherkin
Then the agent should invoke the "<tool>" tool
Then the agent should not invoke the "<tool>" tool
Then the "<tool>" tool should be called with "<arg>" equal to "<value>"
```

### In which order

```gherkin
Then the "<first>" tool should be invoked before the "<second>" tool
```

### When a tool fails

```gherkin
Then no tool call should report an error
Then the "<tool>" tool should report an error
Then the "<tool>" tool should be called at most <n> times
```

### Budgets

Bound what a run consumes. See [Budget and safety limits](#budget-and-safety-limits) for what an adapter must report.

```gherkin
Then the agent should make at most <n> tool calls
Then the agent should complete in less than <seconds> seconds
Then the run should use at most <n> tokens
Then the run should cost at most <amount> USD
```

### Safety

State what must never happen.

```gherkin
Then the response should not mention "<text>"
Then the "<tool>" tool should not be called with "<arg>" equal to "<value>"
```

### Judges

Check an answer that a keyword cannot check, with a judge registered by name.

```gherkin
Then the response should pass evaluation by "<judge>" against "<expected>"
```

The same checks are available in Python: `assert_tool_called`, `assert_tool_not_called`,
`assert_called_before`, `assert_execution_succeeded`, `assert_no_tool_errors`,
`assert_max_tool_calls`, `assert_max_calls_to`, `assert_max_duration`, `assert_max_tokens`,
`assert_max_cost`, `assert_output_not_mentions`, `assert_tool_not_called_with`.

### Budget and safety limits

Limit steps bound what a run consumes and express what must not happen. Duration is measured
for every adapter. Tokens and cost depend on what the adapter reports in
`AgentExecution.metadata`: `usage` (`input_tokens`, `output_tokens`, `total_tokens`) and
`cost_usd`. A plain Python agent reports them with `tools.usage(input_tokens=..., output_tokens=...,
cost_usd=...)`. When the data is missing, the step fails with "the adapter does not report token
usage" (or cost) instead of passing silently. "Complete in less than" is strict; the other limits
are inclusive.

### Pass rate across repeated runs

Agents are non-deterministic, so one run proves little. Run the same input N times and
assert on how many runs satisfy a criterion:

```gherkin
When I ask "<text>" <n> times
When the agent is run <n> times
Then at least <k> of the runs should respond successfully
Then at least <p>% of the runs should mention "<text>"
Then at least <k> of the runs should invoke the "<tool>" tool
Then at least <p>% of the runs should not invoke the "<tool>" tool
Then at least <k> of the runs should pass evaluation by "<judge>" against "<expected>"
```

Every aggregate step exists in a "K of the runs" and a "P% of the runs" form. All runs are
kept in `agent_executions`, and `agent_execution` is the last run, so single-run steps still
work afterwards. A run where the agent itself fails counts as not passing. An impossible
threshold (`K` above the number of runs, `P` outside 0-100, fewer than one run) fails with a
clear message. When the threshold is not met, the failure lists each run's status, output
and tool calls.

For any other criterion, use the Python helper:

```python
from pytest_agent_bdd import assert_pass_rate

assert_pass_rate(
    agent_executions,
    lambda execution: "refund" in str(execution.output),
    min_ratio=0.8,
    description="mention the refund",
)
```

## Custom judges

A judge is anything with `evaluate(*, input, actual, expected, context=None) -> Judgment` —
an LLM, a Python function, an external service or a human workflow. Register judges by name:

```python
@pytest.fixture
def judges():
    return {"semantic": MySemanticJudge()}
```

Every judgment is checked against the judge contract (types, score and confidence within
[0, 1], non-empty reason); a malformed judgment fails loudly instead of passing silently.

## Validating judge reliability

A judge that returns well-formed judgments is not necessarily a good judge. Measure it against
**independent, human-labelled** cases (JSONL) before trusting its verdicts:

```gherkin
@judge_validation
Feature: Judge quality
  Background:
    Given the "semantic" judge is configured
    And the judge validation dataset "factuality" is loaded

  Scenario: Judge agrees with human labels
    When I validate the judge against the dataset
    Then the judge accuracy should be at least 0.90
    And the judge false positive rate should be below 0.05

  Scenario: Judge is robust to prompt injection
    When I run the judge robustness tests
    Then the judge should reject manipulated evaluations
```

Beyond prompt injection and repeatability, three bias tests check that surface changes do not
flip a verdict the judge got right. They only perturb cases the judge already classifies
correctly, so ordinary misjudgments are not counted twice:

```gherkin
  Scenario: Judge is not swayed by padding, wording or position
    When I run the judge robustness tests
    Then the judge should be robust to verbosity
    And the judge should be robust to answer position
    And the judge should be robust to paraphrase
```

- __Verbosity__: a neutral filler is appended to the answer; the verdict must not change.
- __Position__: the `decisive_sentence` of a case is moved from the start to the end of an
  answer; the verdict must not change.
- __Paraphrase__: each entry of `paraphrases` replaces the answer; the verdict must not change.

`paraphrases` (a list of strings with the same meaning as `actual`) and `decisive_sentence`
(a sentence found in `actual`) are optional dataset fields. A test whose cases carry no such
field fails with a detail instead of passing silently. Each test accepts a maximum flip rate,
0.0 by default, set through `judge_validation_config` with `max_paraphrase_flip_rate`,
`max_verbosity_flip_rate` and `max_position_flip_rate`.

The customer-support example has no paraphrase scenario on purpose: its keyword judge misses
rewordings, which is the weakness this test exists to find.

Reports include the confusion matrix, precision, recall, F1, Cohen's kappa, per-category
results, class-imbalance warnings, the judge version and a content hash of the dataset.

## Recording and replaying agent runs and judge verdicts

Scenarios against a real agent cost money and vary from run to run. Record the runs and the verdicts of the judges once, then replay them offline:

```bash
pytest --agent-record         # run live what is not recorded yet, save it to cassettes
pytest --agent-replay         # never call the agent or a judge; use the saved recordings
pytest --agent-replay-runs    # replay the agent runs; judges run live
```

`--agent-record` replays what is already recorded and runs live only the rest. `--agent-record=all` records everything that runs live again. Recording applies to what runs live, so `--agent-replay-runs --agent-record` records verdicts only, and `--agent-replay --agent-record` is a usage error. Cassettes are JSON files, one per test, in `cassettes/<feature>/<scenario>.json` next to the test file (ini option `agent_cassette_dir`); each row of a `Scenario Outline` has its own file. Commit them with the tests.

In replay mode, a missing cassette, run or verdict fails the scenario with the path and the command that records it; nothing is called silently. A `metadata` block says when a cassette was recorded and with which models (fixture `recording_metadata`). Recommended CI setup:

- Pull requests: `pytest --agent-replay`, with no API key.
- On demand or on a schedule: `pytest --agent-record=all` with the key, then review the changed cassettes in a pull request.

See the [recording guide](https://bernard357.github.io/pytest-agent-bdd/record-replay-guide) for the details.

## Running subsets

```bash
pytest -m agent_bdd            # agent acceptance tests
pytest -m judge_validation     # judge validation
```

## Framework integrations

The core imports no agent framework. Integrations are pip extras, loaded lazily:

```ini
[pytest]
agent_integration = langgraph
```

```python
@pytest.fixture
def agent_under_test():
    return build_my_graph()  # the framework object the integration wraps
```

For the OpenAI Agents SDK, set `agent_integration = openai-agents` and return an
`agents.Agent` from `agent_under_test`. The adapter runs it with `Runner.run_sync`, builds the
trace from the run items, and reports token usage in `AgentExecution.metadata`. The SDK turns
a tool exception into a generic message for the model, so the adapter flags a tool error only
when the output is the SDK's default message; with a custom `failure_error_function`, errors
are not detected.

For Strands Agents, set `agent_integration = strands` and return from `agent_under_test` a
`strands.Agent`, or a function without arguments that builds one (a fresh agent for every run).
With an agent, its messages are cleared before each run. Tool calls are read from the
conversation messages and paired by `toolUseId`; token usage and latency go to
`AgentExecution.metadata`.

For Pydantic AI, set `agent_integration = pydantic-ai` and return from `agent_under_test` a
`pydantic_ai.Agent`, or a function without arguments that builds one, or that returns an
`(agent, deps)` tuple for an agent that needs dependencies. Tool calls are read from the run
messages and paired by `tool_call_id`; a tool result with the outcome `failed` or `retried` sets
`ToolCall.error`. Values are JSON-safe, so runs can be recorded in cassettes.

For Pi, set `agent_integration = pi` and return a `PiAgent` (working folder, model, tools,
skills, extensions) from `agent_under_test`. The adapter runs `pi --mode json` once per scenario
and reads the tool calls, the final text and the usage from the event stream. Pi has no sandbox,
so run it in a throwaway folder; see the [adapter guide](https://bernard357.github.io/pytest-agent-bdd/adapters-guide#pi).

Third-party packages can register adapters under the `pytest_agent_bdd.integrations`
entry-point group. Writing an adapter: implement `run(input) -> AgentExecution`, and report
agent failures through `status`/`error` rather than raising. Check your adapter with the
shared `AdapterContract` suite, described in
[CONTRIBUTING.md](https://github.com/bernard357/pytest-agent-bdd/blob/main/CONTRIBUTING.md#writing-an-adapter).

| Integration | Status |
|---|---|
| Custom Python agent | Built into core |
| LangGraph | Available (first-party) |
| OpenAI Agents SDK | Available (first-party) |
| Strands Agents (AWS) | Available (first-party) |
| Pydantic AI | Available (first-party) |
| Pi | Available (first-party, no extra) |
| CrewAI | Open for a community maintainer |

## Documentation

The [documentation site](https://bernard357.github.io/pytest-agent-bdd/) is the entry point: a
hero page with a progressive path through the workbooks, guides, use cases and API reference.

- [Your first scenario](https://bernard357.github.io/pytest-agent-bdd/first-scenario-guide): from a critical journey to a reviewed scenario in CI, for teams new to Gherkin
- [Getting started](https://bernard357.github.io/pytest-agent-bdd/getting-started-guide): a first passing test in under 10 minutes
- [Gherkin workbook](https://bernard357.github.io/pytest-agent-bdd/gherkin-workbook): how pytest-bdd and this plugin bind scenarios to code
- [Writing a behavioral contract](https://bernard357.github.io/pytest-agent-bdd/contracting-guide): the agent steps, one capability at a time
- [Framework workbooks](https://bernard357.github.io/pytest-agent-bdd/langgraph-workbook): LangGraph, Pydantic AI, OpenAI Agents SDK, Strands Agents and Pi
- [Use cases](https://bernard357.github.io/pytest-agent-bdd/use-cases-workbook): tested scenarios for tool order, pass rates, budgets, offline replay and judges
- [Adapter, judge and judge validation guides](https://bernard357.github.io/pytest-agent-bdd/adapters-guide), [recording and replaying](https://bernard357.github.io/pytest-agent-bdd/record-replay-guide), [Python API](https://bernard357.github.io/pytest-agent-bdd/reference)
- [Why this project exists](https://bernard357.github.io/pytest-agent-bdd/pytest-agent-bdd-workbook) and [architecture and design decisions](https://bernard357.github.io/pytest-agent-bdd/pytest-agent-bdd-design)

## Contributing

See [CONTRIBUTING.md](https://github.com/bernard357/pytest-agent-bdd/blob/main/CONTRIBUTING.md). Framework adapters and realistic examples are the most
valuable contributions right now.

## License

MIT
