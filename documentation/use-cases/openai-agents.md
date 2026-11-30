# Check an OpenAI Agents SDK agent

I want to run Gherkin scenarios against an agent built with the OpenAI Agents SDK, without an API key.

__What you need to know.__ A scenario is a short test written in Gherkin, made of steps that start with Given, When or Then. An adapter connects the OpenAI Agents SDK to those steps. See the [Gherkin workbook](../gherkin-workbook.md) for the format and [Getting started](../getting-started.md) for a first test.

## The setup

Install the extra and select the integration.

```shell
$ pip install "pytest-agent-bdd[openai-agents]"
```

```ini
[pytest]
agent_integration = openai-agents
```

The tools below come from the adapter's own tests, which run offline with a scripted stub model.

<<< @/../tests/test_openai_agents.py#tools{python}

The `agent_under_test` fixture returns what the adapter wraps. Return an `agents.Agent`. The fixture is function-scoped, so each scenario gets a fresh agent.

```python
import pytest
from agents import Agent
from openai_agents_stub import StubModel, message, tool_call  # the stub model of tests/


@pytest.fixture
def agent_under_test():
    return Agent(
        name="support",
        model=StubModel(
            [tool_call("lookup_order", '{"order_id": "ORD-1"}', "c1")],
            [tool_call("process_refund", '{"order_id": "ORD-1"}', "c2")],
            [message("Refund issued.")],
        ),
        tools=[lookup_order, process_refund],
    )
```

## The scenario

No `.feature` file of the repository covers this framework: its adapter is tested with plain pytest. This scenario is copied from the [LangGraph example](langgraph-agent.md) and I ran it with the setup above, so it is checked, but it is not imported from a tested file.

```gherkin
@agent_bdd
Feature: The agent looks an order up before refunding it
  Scenario: Look up an order before refunding it
    When I ask "Refund order ORD-1"
    Then the "lookup_order" tool should be invoked before the "process_refund" tool
    And the "process_refund" tool should be called with "order_id" equal to "ORD-1"
    And no tool call should report an error
```

Bind the feature files to pytest as in any other project.

```python
from pytest_bdd import scenarios

scenarios("features")
```

## Run it

```shell
$ pytest
```

## What a failure looks like

I scripted the stub model to skip the lookup and refund directly.

```text
    pytest_agent_bdd.assertions.AgentBehaviorError: Tool 'lookup_order' was never called.

    --- agent execution ---
    status: completed
    input: {"message": "Refund order ORD-1"}
    output: Refund issued.
    tool calls:
      1. process_refund({"order_id": "ORD-1"})
    trace (first 5 of 5):
      - {"event": "run_started", "t": 761229.824953875}
      - {"event": "tool_call", "t": 761229.853444083, "tool": "process_refund", "arguments": {"order_id": "ORD-1"}}
      - {"event": "tool_output", "t": 761229.853447791, "call_id": "c2", "error": false}
      - {"event": "message", "t": 761229.853450541, "agent": "support"}
      - {"event": "run_finished", "t": 761229.853454083, "status": "completed"}
```

## Next

- [Writing an adapter](../guides/adapters.md) describes how the adapter reads this framework.
