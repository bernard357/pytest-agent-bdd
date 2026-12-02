# Getting started

This guide takes you from an empty virtual environment to a passing acceptance test in under 10 minutes. It needs no API key: the agent is a plain Python function.

New to Gherkin? Read the [Gherkin workbook](gherkin-workbook.md) first, or come back to it when a word is unfamiliar.

## Install



The core package imports no agent framework. Framework integrations are extras, such as `pip install "pytest-agent-bdd[langgraph]"`.

## Wrap your agent

Any Python callable `agent(input, tools)` works. The `tools` argument records tool calls, so the plugin can assert on them.



Expose it to the tests as the `agent` fixture:



## Describe the behavior



## Bind the features and run





## Read a failure

Change the agent so that it no longer calls `lookup_policy` and run `pytest` again. The failure message shows the expectation, the agent output, the tool calls in order and a trace excerpt:



## Run the complete example

The repository contains a deterministic customer-support agent with six scenarios and a judge validation suite, in [examples/customer-support](https://github.com/bernard357/pytest-agent-bdd/tree/main/examples/customer-support).



## Next steps

The guide [Writing a behavioral contract](contracting-guide.md) explains each step, with an example, in the order a contract grows.


A complete scenario uses most of the groups below. The agent is a purchasing assistant:



The steps are grouped by purpose.

### Setting the scene

Prepare the input before the agent runs.



### Running the agent

Run the agent once, or several times.



The first two steps run the agent once. The `n times` step runs it several times, see [pass rates](contracting-guide.md#pass-rates). To check the run, use `Then the agent should respond successfully` and `Then the response should mention "<text>"`.

### Which tools are called

Check the path, not only the answer, and the values passed.



### In which order



### When a tool fails



### Budgets

Bound what a run consumes. See [Budget and safety limits](#budget-and-safety-limits) for what an adapter must report.



### Safety

State what must never happen.



### Judges

Check an answer that a keyword cannot check, with a judge registered by name.



### Fixtures

The steps share data through these fixtures.

| Fixture | Purpose |
|---|---|
| `agent` | Agent under test. Override it in `conftest.py`. |
| `agent_input` | Mutable scenario input filled by Given steps. |
| `agent_execution` | Normalized record of the latest run. |
| `agent_result` | Final output. |
| `agent_trace` | Execution trajectory. |
| `tool_calls` | Tool invocation records. |
| `agent_state` | Final agent state. |
| `judges` | Named judge registry (optional). |
| `judge_validation_config` | Thresholds for judge validation (optional). |

All fixtures are function-scoped, so executions, tool calls and state never leak between scenarios.

### Budget and safety limits

Limit steps bound what a run consumes and express what must not happen. Duration is measured
for every adapter. Tokens and cost depend on what the adapter reports in
`AgentExecution.metadata`: `usage` (`input_tokens`, `output_tokens`, `total_tokens`) and
`cost_usd`. A plain Python agent reports them with `tools.usage(input_tokens=..., output_tokens=...,
cost_usd=...)`. When the data is missing, the step fails with "the adapter does not report token
usage" (or cost) instead of passing silently. "Complete in less than" is strict; the other limits
are inclusive.

Run subsets with markers:



### From a Spec Kit specification

Already writing specifications with GitHub Spec Kit? The guide
[From a Spec Kit spec to executable scenarios](spec-kit-guide.md) turns `spec.md`
acceptance scenarios into drafted feature files, tagged `@FR-xxx` for traceability.
