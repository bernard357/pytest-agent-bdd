---
sidebar_label: LangGraph
---
# LangGraph workbook

LangGraph builds agents as state graphs: nodes run code or tools, edges decide what runs next, and a checkpointer can hold state between turns. pytest-agent-bdd runs the graph once per scenario and turns its node updates and tool calls into an `AgentExecution`, so a scenario can check the path the graph took, not only its final answer.

__What you need to know.__ A scenario is a short test written in Gherkin, made of steps that start with Given, When or Then. An adapter connects your agent framework to those steps and turns each run into an `AgentExecution`, the record that the steps check. See the [Gherkin workbook](gherkin-workbook.md) for the format and [Getting started](getting-started-guide.md) for a first test.

## How we instrument LangGraph

The adapter (`src/pytest_agent_bdd/integrations/langgraph.py`) streams the graph, collects node updates as trace events and pairs each tool call with its result by tool-call id. A tool result with an error sets `ToolCall.error`, so `no tool call should report an error` works on a graph. The final state and token usage land in `AgentExecution.metadata`. The adapter reports agent failures through `status` and `error` instead of raising.

## Add pytest-agent-bdd to a project with LangGraph

### Install and select the integration

```shell
$ pip install "pytest-agent-bdd[langgraph]"
```

```ini
[pytest]
agent_integration = langgraph
```

You provide the framework object through the `agent_under_test` fixture; the integration wraps it and runs it for each scenario. Function-scoped fixtures keep scenarios isolated.

Use a fixture that builds the graph, so every scenario gets a fresh run:

```python
@pytest.fixture
def agent_under_test():
    return build_my_graph()
```

The example below runs offline with a fake chat model, so no API key is needed.

<<< @/../examples/langgraph/conftest.py{{python}}

<<< @/../examples/langgraph/test_langgraph_agent.py{{python}}

The graph is chosen by a Given step, so each scenario can run its own graph.

## The scenario

<<< @/../examples/langgraph/features/langgraph_agent.feature{{gherkin}}

## Try it

```shell
$ pip install "pytest-agent-bdd[langgraph]"
$ pytest examples/langgraph
```

## Next steps

- [Writing a behavioral contract](contracting-guide.md) teaches the steps one capability at a time.
- [Writing an adapter](adapters-guide.md) explains how the integration reads the graph.
- [Gherkin workbook](gherkin-workbook.md) covers the scenario format.
