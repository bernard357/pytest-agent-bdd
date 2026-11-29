# Getting started

This guide takes you from an empty virtual environment to a passing acceptance test in under 10 minutes. It needs no API key: the agent is a plain Python function.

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
$ pip install -e .
$ pytest examples/customer-support
```

## Built-in fixtures and steps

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

```gherkin
Given the agent input "<text>"
Given the agent input field "<key>" is "<value>"
When I ask "<text>"
When the agent is run
Then the agent should respond successfully
Then the response should mention "<text>"
Then the agent should invoke the "<tool>" tool
Then the agent should not invoke the "<tool>" tool
Then the "<tool>" tool should be called with "<arg>" equal to "<value>"
Then the "<first>" tool should be invoked before the "<second>" tool
Then no tool call should report an error
Then the response should pass evaluation by "<judge>" against "<expected>"
```

Run subsets with markers:

```shell
$ pytest -m agent_bdd
$ pytest -m judge_validation
```
