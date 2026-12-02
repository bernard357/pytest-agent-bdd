---
sidebar_label: Pydantic AI
---
# Pydantic AI workbook

Pydantic AI builds typed agents around a model, tools and optional dependencies. It already records run messages and computes token cost, which makes it a good fit for behavioral scenarios: pytest-agent-bdd reads that run and exposes its tool calls, usage and cost to the steps.

__What you need to know.__ A scenario is a short test written in Gherkin, made of steps that start with Given, When or Then. An adapter connects your agent framework to those steps and turns each run into an `AgentExecution`, the record that the steps check. See the [Gherkin workbook](gherkin-workbook.md) for the format and [Getting started](getting-started-guide.md) for a first test.

## How we instrument Pydantic AI

The adapter (`src/pytest_agent_bdd/integrations/pydantic_ai.py`) pairs each `ToolCallPart` with its `ToolReturnPart` by `tool_call_id`; an outcome of `failed` or `retried` sets `ToolCall.error`. Token usage goes to `metadata["usage"]` and cost to `metadata["cost_usd"]`, summed from Pydantic AI's own pricing. A run that cannot be priced reports no cost at all, so a cost budget never passes on a partial sum. Tool results are JSON-safe, so a run can be recorded in a cassette. Replace the model with `FunctionModel` or `TestModel` to test without a provider.

## Add pytest-agent-bdd to a project with Pydantic AI

### Install and select the integration

```shell
$ pip install "pytest-agent-bdd[pydantic-ai]"
```

```ini
[pytest]
agent_integration = pydantic-ai
```

You provide the framework object through the `agent_under_test` fixture; the integration wraps it and runs it for each scenario. Function-scoped fixtures keep scenarios isolated.

Return an agent, a builder function, or a builder that returns an `(agent, deps)` tuple for an agent with dependencies:

```python
@pytest.fixture
def agent_under_test():
    return build_my_agent()
```

The tools below come from the adapter's own tests, which run offline with a scripted stub model.

<<< @/../tests/test_pydantic_ai.py#tools{{python}}

No `.feature` file of the repository covers this framework: its adapter is tested with plain pytest. The scenario below is copied from the [LangGraph example](langgraph-workbook.md); it is checked, but it is not imported from a tested file.

<<< @/../examples/langgraph/features/langgraph_agent.feature{{gherkin}}

## Try it

```shell
$ pip install "pytest-agent-bdd[pydantic-ai]"
$ pytest -m agent_bdd
```

## Add pytest-agent-bdd to a project with Pydantic AI

1. Install the extra above and select the integration in `pytest.ini`.
2. Return the framework object from an `agent_under_test` fixture in `conftest.py`. Return a builder function when the framework keeps state between runs, so every scenario gets a fresh agent.
3. Write a `.feature` file with scenarios that state what the agent must do and must never do, then bind it to pytest as in any other pytest-bdd project.
4. Run `pytest -m agent_bdd`. Replay recorded runs in CI with `--agent-replay` once you have committed cassettes.

The same steps work with every framework: switching `agent_integration` changes the adapter, not the scenario.

## Next steps

- [Writing a behavioral contract](contracting-guide.md) teaches the steps one capability at a time.
- [Writing an adapter](adapters-guide.md) explains how the integration reads Pydantic AI.
- [Gherkin workbook](gherkin-workbook.md) covers the scenario format.
