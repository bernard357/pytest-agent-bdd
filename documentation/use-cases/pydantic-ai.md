# Check a Pydantic AI agent

I want to run Gherkin scenarios against an agent built with Pydantic AI, without calling a provider.

__What you need to know.__ A scenario is a short test written in Gherkin, made of steps that start with Given, When or Then. An adapter connects Pydantic AI to those steps. See the [Gherkin workbook](../gherkin-workbook.md) for the format and [Getting started](../getting-started.md) for a first test.

## The setup

Install the extra and select the integration.

```shell
$ pip install "pytest-agent-bdd[pydantic-ai]"
```

```ini
[pytest]
agent_integration = pydantic-ai
```

The tools below come from the adapter's own tests, which run offline with a scripted stub model.

<<< @/../tests/test_pydantic_ai.py#tools{python}

The `agent_under_test` fixture returns what the adapter wraps. A function that builds the agent gives every run a fresh agent.

```python
import pytest
from pydantic_ai import Agent
from pydantic_ai_stub import scripted, text_turn, tool_turn  # the stub model of tests/


@pytest.fixture
def agent_under_test():
    def build():
        agent = Agent(
            scripted(
                tool_turn(("lookup_order", {"order_id": "ORD-1"}, "c1")),
                tool_turn(("process_refund", {"order_id": "ORD-1"}, "c2")),
                text_turn("Refund issued."),
            )
        )
        agent.tool_plain(lookup_order)
        agent.tool_plain(process_refund)
        return agent

    return build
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
      - {"event": "run_started", "t": 761211.966556375}
      - {"event": "tool_call", "t": 761211.988137208, "tool": "process_refund", "arguments": {"order_id": "ORD-1"}}
      - {"event": "tool_output", "t": 761211.988140416, "call_id": "c2", "error": false}
      - {"event": "message", "t": 761211.9881415, "model": "function:respond:"}
      - {"event": "run_finished", "t": 761211.988144791, "status": "completed"}
```

## Next

- [Writing an adapter](../guides/adapters.md) describes how the adapter reads this framework.
