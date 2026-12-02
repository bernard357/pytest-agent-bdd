---
sidebar_label: OpenAI Agents SDK
---
# OpenAI Agents SDK workbook

The OpenAI Agents SDK runs agents with tools, handoffs and guards, and reports the run as a list of items. pytest-agent-bdd reads those items as a trace and as tool calls, so a scenario can check what the agent did without an API key.

__What you need to know.__ A scenario is a short test written in Gherkin, made of steps that start with Given, When or Then. An adapter connects your agent framework to those steps and turns each run into an `AgentExecution`, the record that the steps check. See the [Gherkin workbook](gherkin-workbook.md) for the format and [Getting started](getting-started-guide.md) for a first test.

## How we instrument the OpenAI Agents SDK

The adapter (`src/pytest_agent_bdd/integrations/openai_agents.py`) runs the agent with `Runner.run_sync`, builds the trace from the run items and reports token usage in `AgentExecution.metadata`. The SDK turns a tool exception into a generic message for the model, so the adapter flags a tool error only when the output is the SDK's default message; with a custom `failure_error_function`, errors are not detected.

## Add pytest-agent-bdd to a project with the OpenAI Agents SDK

### Install and select the integration

```shell
$ pip install "pytest-agent-bdd[openai-agents]"
```

```ini
[pytest]
agent_integration = openai-agents
```

You provide the framework object through the `agent_under_test` fixture; the integration wraps it and runs it for each scenario. Function-scoped fixtures keep scenarios isolated.

Return an `agents.Agent` from the fixture. The fixture is function-scoped, so each scenario gets a fresh agent:

```python
@pytest.fixture
def agent_under_test():
    return build_my_agent()
```

The tools below come from the adapter's own tests, which run offline with a scripted stub model.

<<< @/../tests/test_openai_agents.py#tools{{python}}

No `.feature` file of the repository covers this framework: its adapter is tested with plain pytest. The scenario below is copied from the [LangGraph example](langgraph-workbook.md); it is checked, but it is not imported from a tested file.

<<< @/../examples/langgraph/features/langgraph_agent.feature{{gherkin}}

## Try it

```shell
$ pip install "pytest-agent-bdd[openai-agents]"
$ pytest -m agent_bdd
```

## Add pytest-agent-bdd to a project with the OpenAI Agents SDK

1. Install the extra above and select the integration in `pytest.ini`.
2. Return the framework object from an `agent_under_test` fixture in `conftest.py`. Return a builder function when the framework keeps state between runs, so every scenario gets a fresh agent.
3. Write a `.feature` file with scenarios that state what the agent must do and must never do, then bind it to pytest as in any other pytest-bdd project.
4. Run `pytest -m agent_bdd`. Replay recorded runs in CI with `--agent-replay` once you have committed cassettes.

The same steps work with every framework: switching `agent_integration` changes the adapter, not the scenario.

## Next steps

- [Writing a behavioral contract](contracting-guide.md) teaches the steps one capability at a time.
- [Writing an adapter](adapters-guide.md) explains how the integration reads the OpenAI Agents SDK.
- [Gherkin workbook](gherkin-workbook.md) covers the scenario format.
