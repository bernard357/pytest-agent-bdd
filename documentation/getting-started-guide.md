# Getting started

This guide takes you from an empty virtual environment to a passing acceptance test in under 10 minutes. It needs no API key: the agent is a plain Python function.

New to Gherkin? Read the [Gherkin workbook](gherkin-workbook.md) first, or come back to it when a word is unfamiliar. Writing the first scenario of your team? [Your first scenario](first-scenario-guide.md) is the longer path.

## Install

```shell
$ python -m venv .venv
$ source .venv/bin/activate
$ pip install pytest-agent-bdd
```

The core package imports no agent framework. Framework integrations are extras, such as `pip install "pytest-agent-bdd[langgraph]"`.

## Wrap your agent

Any Python callable `agent(input, tools)` works. The `tools` argument records tool calls, so the plugin can assert on them.

```python
# support_agent.py
from pytest_agent_bdd import ToolRecorder


def lookup_policy() -> str:
    return "Refunds are accepted within 30 days of delivery."


def support_agent(input: dict, tools: ToolRecorder) -> str:
    message = str(input.get("message", ""))
    if "refund" in message.lower():
        return tools.call("lookup_policy", lookup_policy)
    return "I have forwarded your request to a colleague."
```

Expose it to the tests as the `agent` fixture:

```python
# conftest.py
import pytest
from pytest_agent_bdd import CallableAdapter
from support_agent import support_agent


@pytest.fixture
def agent():
    return CallableAdapter(support_agent)
```

## Describe the behavior

```gherkin
# features/support.feature
Feature: Support agent
  Scenario: Answer a refund policy question
    When I ask "Can I get a refund within 30 days?"
    Then the agent should respond successfully
    And the agent should invoke the "lookup_policy" tool
    And the response should mention "refund"
```

## Bind the features and run

```python
# test_support.py
from pytest_bdd import scenarios

scenarios("features")
```

```shell
$ pytest
```

## Read a failure

Change the agent so that it no longer calls `lookup_policy` and run `pytest` again. The failure message shows the expectation, the agent output, the tool calls in order and a trace excerpt:

```text
AgentBehaviorError: Expected tool 'lookup_policy' to be called, but it was not.

--- agent execution ---
status: completed
input: {"message": "Can I get a refund within 30 days?"}
output: Refunds are accepted within 30 days of delivery.
tool calls: (none)
trace (first 2 of 2):
  - {"event": "run_started", "t": 753859.397783083}
  - {"event": "run_finished", "t": 753859.397785458, "status": "completed"}
```

## Run the complete example

The repository contains a deterministic customer-support agent with six scenarios and a judge validation suite, in [examples/customer-support](https://github.com/bernard357/pytest-agent-bdd/tree/main/examples/customer-support).

```shell
$ git clone https://github.com/bernard357/pytest-agent-bdd
$ cd pytest-agent-bdd
$ make setup
$ uv run pytest examples/customer-support
```

## Next steps
The guide [Writing a behavioral contract](contracting-guide.md) explains each step, with an example, in the order a contract grows.

A team that has never written Gherkin may prefer [Your first scenario](first-scenario-guide.md): one journey, one reviewed scenario, running in CI.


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

The first two steps run the agent once. The `n times` step runs it several times, see [pass rates](contracting-guide.md#pass-rates). To check the run, use `Then the agent should respond successfully` and `Then the response should mention "<text>"`.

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

```shell
$ pytest -m agent_bdd
$ pytest -m judge_validation
```

### From a Spec Kit specification

Already writing specifications with GitHub Spec Kit? The guide
[From a Spec Kit spec to executable scenarios](spec-kit-guide.md) turns `spec.md`
acceptance scenarios into drafted feature files, tagged `@FR-xxx` for traceability.
