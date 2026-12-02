---
sidebar_label: Strands Agents
---
# Strands Agents workbook

Strands Agents builds agents around a model, tools and conversation messages. pytest-agent-bdd reads those messages as tool calls and usage, so a scenario can check what an agent did without calling a model.

__What you need to know.__ A scenario is a short test written in Gherkin, made of steps that start with Given, When or Then. An adapter connects your agent framework to those steps and turns each run into an `AgentExecution`, the record that the steps check. See the [Gherkin workbook](gherkin-workbook.md) for the format and [Getting started](getting-started-guide.md) for a first test.

## How we instrument Strands Agents

The adapter (`src/pytest_agent_bdd/integrations/strands.py`) reads tool calls from the conversation messages, pairing each `toolUse` block with the `toolResult` of the same `toolUseId`; a result with status `error` sets `ToolCall.error`. Token usage goes to `metadata["usage"]` and latency to `metadata["duration_s"]`. The trace holds run, tool call, tool output and message events; reasoning blocks and streamed tool events are not captured.

## Add pytest-agent-bdd to a project with Strands Agents

### Install and select the integration

```shell
$ pip install "pytest-agent-bdd[strands]"
```

```ini
[pytest]
agent_integration = strands
```

You provide the framework object through the `agent_under_test` fixture; the integration wraps it and runs it for each scenario. Function-scoped fixtures keep scenarios isolated.

Return a `strands.Agent`, or a function that builds one. A builder is safer: with an agent, the adapter clears its messages before each run, and with a builder every scenario gets a fresh agent.

```python
@pytest.fixture
def agent_under_test():
    return build_my_agent()
```

The tools below come from the adapter's own tests, which run offline with a scripted stub model.

<<< @/../tests/test_strands.py#tools{{python}}

No `.feature` file of the repository covers this framework: its adapter is tested with plain pytest. The scenario below is copied from the [LangGraph example](langgraph-workbook.md); it is checked, but it is not imported from a tested file.

<<< @/../examples/langgraph/features/langgraph_agent.feature{{gherkin}}

## Try it

```shell
$ pip install "pytest-agent-bdd[strands]"
$ pytest -m agent_bdd
```

## Add pytest-agent-bdd to a project with Strands Agents

1. Install the extra above and select the integration in `pytest.ini`.
2. Return the framework object from an `agent_under_test` fixture in `conftest.py`. Return a builder function when the framework keeps state between runs, so every scenario gets a fresh agent.
3. Write a `.feature` file with scenarios that state what the agent must do and must never do, then bind it to pytest as in any other pytest-bdd project.
4. Run `pytest -m agent_bdd`. Replay recorded runs in CI with `--agent-replay` once you have committed cassettes.

The same steps work with every framework: switching `agent_integration` changes the adapter, not the scenario.

## Next steps

- [Writing a behavioral contract](contracting-guide.md) teaches the steps one capability at a time.
- [Writing an adapter](adapters-guide.md) explains how the integration reads Strands Agents.
- [Gherkin workbook](gherkin-workbook.md) covers the scenario format.
