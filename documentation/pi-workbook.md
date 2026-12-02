---
sidebar_label: Pi
---
# Pi workbook

Pi is a command-line coding agent, not a Python framework: it reads and writes files in a working folder and emits a JSON event stream. pytest-agent-bdd runs `pi --mode json` once per scenario and checks the tool calls found in that stream, not just the final text.

__What you need to know.__ A scenario is a short test written in Gherkin, made of steps that start with Given, When or Then. An adapter connects your agent framework to those steps and turns each run into an `AgentExecution`, the record that the steps check. See the [Gherkin workbook](gherkin-workbook.md) for the format and [Getting started](getting-started-guide.md) for a first test.

## How we instrument Pi

The adapter (`src/pytest_agent_bdd/integrations/pi.py`) pairs `tool_execution_start` and `tool_execution_end` events by `toolCallId`; a result with `isError` sets `ToolCall.error`. The output is the text of the last assistant message. Token usage, cost when Pi prices the model, and the number of model requests go to `metadata`. A run that never emits `agent_settled`, times out, ends on a model error or emits an invalid record is reported as failed through `status`/`error`.

Pi has no sandbox: its tools run with your permissions. Use a throwaway `cwd` such as `tmp_path`, restrict `tools`, and run CI in a container. To test without a model, serve a scripted OpenAI-compatible endpoint or point `executable` at a script that replays recorded JSON lines.

## Add pytest-agent-bdd to a project with Pi

Pi needs no Python extra. Install Pi (Node.js 22.19 or newer), then select the integration:

```ini
[pytest]
agent_integration = pi
```

```shell
$ npm install -g --ignore-scripts @earendil-works/pi-coding-agent
```

Return a `PiAgent` that describes the run (working folder, model, tools, skills, extensions):

```python
@pytest.fixture
def agent_under_test():
    return PiAgent(cwd=tmp_path, provider="openai", model="gpt-5", tools=["read"])
```

Each scenario runs in a throwaway working folder that holds `notes.txt`. The example below plays a scripted model, so the run is deterministic. With a real model, drop the scripted server and name your provider and model.

<<< @/../examples/pi/conftest.py{python}

<<< @/../examples/pi/test_pi_agent.py{python}

## The scenario

<<< @/../examples/pi/features/pi_agent.feature{gherkin}

The Given steps write the turns that the scripted model will play.

## Add pytest-agent-bdd to a project with Pi

1. Install the extra above and select the integration in `pytest.ini`.
2. Return the framework object from an `agent_under_test` fixture in `conftest.py`. Return a builder function when the framework keeps state between runs, so every scenario gets a fresh agent.
3. Write a `.feature` file with scenarios that state what the agent must do and must never do, then bind it to pytest as in any other pytest-bdd project.
4. Run `pytest -m agent_bdd`. Replay recorded runs in CI with `--agent-replay` once you have committed cassettes.

The same steps work with every framework: switching `agent_integration` changes the adapter, not the scenario.

## Next steps

- [Writing a behavioral contract](contracting-guide.md) teaches the steps one capability at a time.
- [Writing an adapter](adapters-guide.md) explains how the integration reads Pi.
- [Gherkin workbook](gherkin-workbook.md) covers the scenario format.
