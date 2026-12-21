# Writing an adapter

An adapter is the only boundary between the plugin and an agent framework. It runs the agent and translates the result into a normalized `AgentExecution`, so the same Gherkin scenario runs against any framework. This boundary is what makes the contract independent of the agent harness: the scenarios do not know which framework produced the run, so you can change framework, or change methodology, and the contract still runs.

__What you need to know.__ A scenario is a short test written in Gherkin, made of steps that start with Given, When or Then. An adapter connects your agent framework to those steps and turns each run into an `AgentExecution`, the record that the steps check. See the [Gherkin workbook](gherkin-workbook.md) for the format and [Getting started](getting-started-guide.md) for a first test.

## The protocol

```python
class AgentAdapter(Protocol):
    def run(self, input: Any) -> AgentExecution: ...
```

An `AgentExecution` records the input, the output, the tool calls, the trace, the initial and final state, a `status`, an optional `error` and free-form `metadata`. See the [reference](reference.md).

The one rule that matters: __agent failures are reported, never raised.__ When the agent crashes, set `status` and `error` on the execution. This way an agent failure is never confused with a failed assertion.

## Custom Python agents

`CallableAdapter` wraps any function `agent(input, tools)`. The `ToolRecorder` passed as `tools` has three methods:

- `tools.call(name, func, **arguments)` runs `func` and records the call, its result and any error.
- `tools.record(name, result, **arguments)` records a call that ran elsewhere.
- `tools.event(kind, **data)` adds an entry to the trace.

## Framework integrations

Write an adapter for a framework in four steps:

1. Implement `run(input) -> AgentExecution`. The LangGraph adapter in `src/pytest_agent_bdd/integrations/langgraph.py` is a model.
2. Register it in `BUILTIN_INTEGRATIONS`, or publish it from your own package under the `pytest_agent_bdd.integrations` entry-point group:

    ```toml
    [project.entry-points."pytest_agent_bdd.integrations"]
    myframework = "pytest_agent_bdd_myframework:MyFrameworkAdapter"
    ```

3. Add tests with a mocked or deterministic execution, and a runnable example.
4. Document what your adapter cannot capture: trace, state, tool results.

Users activate an integration in `pytest.ini`:

```ini
[pytest]
agent_integration = myframework
```

They provide the framework object through the `agent_under_test` fixture, and the integration wraps it.

## Strands Agents

Install the extra and select the integration:

```ini
[pytest]
agent_integration = strands
```

The `agent_under_test` fixture returns a `strands.Agent`, or a function without arguments that builds one. A function is the safer choice: every run gets a fresh agent. With an agent, the adapter clears its messages before each run, so scenarios stay isolated. The adapter tells the two apart with `isinstance(obj, strands.Agent)`, because an agent is itself callable.

```python
import pytest
from strands import Agent


@pytest.fixture
def agent_under_test():
    return lambda: Agent(tools=[lookup_order])
```

Tool calls are read from the conversation messages: each `toolUse` block is paired with the `toolResult` block of the same `toolUseId`, and a result with status `error` sets `ToolCall.error`. Token usage goes to `metadata["usage"]` and latency to `metadata["duration_s"]`. The trace holds the run, tool call, tool output and message events; reasoning blocks and streamed tool events are not captured.

## Pydantic AI

Install the extra and select the integration:

```ini
[pytest]
agent_integration = pydantic-ai
```

The `agent_under_test` fixture returns a `pydantic_ai.Agent`, or a function without arguments that builds one. An agent keeps no conversation between runs, so scenarios are isolated either way. The adapter tells the two apart with `isinstance(obj, AbstractAgent)`. An agent that needs dependencies (`deps_type`) is built by a function that returns an `(agent, deps)` tuple.

```python
import pytest
from pydantic_ai import Agent


@pytest.fixture
def agent_under_test():
    return lambda: (Agent("openai:gpt-5", deps_type=Shop, tools=[lookup_order]), Shop())
```

Tool calls are read from the run messages: each `ToolCallPart` is paired with the `ToolReturnPart` of the same `tool_call_id`, and an outcome of `failed` or `retried` sets `ToolCall.error`. The tool that delivers a structured output is not a tool call, and a structured output becomes its JSON text. Tool results are converted to JSON values, so a run can be recorded in a cassette. Token usage goes to `metadata["usage"]`. The cost goes to `metadata["cost_usd"]`, summed from the cost that Pydantic AI computes for each response with `genai-prices`. The adapter holds no price table, so it never goes stale. Pydantic AI computes the cost from release 2.23; with an earlier release the adapter reports no `cost_usd`. A response of a model that `genai-prices` does not know has no cost, and the adapter then reports no `cost_usd` at all: a partial sum would pass a budget that the run may exceed, and `Then the run should cost at most <c> USD` fails with "The adapter does not report cost." instead. The scripted `FunctionModel` and `TestModel` are never priced. Extra keyword arguments of the adapter, such as `usage_limits`, are passed to `Agent.run_sync`. A run that raises keeps the tool calls made before the failure.

To test without a provider, replace the model with `FunctionModel` or `TestModel` through `agent.override(model=...)`, and set `pydantic_ai.models.ALLOW_MODEL_REQUESTS = False`.

## Pi

Pi is a command-line agent, not a Python framework, so there is nothing to install from PyPI and no extra. Install Pi (Node.js 22.19 or newer), then select the integration:

```bash
npm install -g --ignore-scripts @earendil-works/pi-coding-agent
```

```ini
[pytest]
agent_integration = pi
```

The `agent_under_test` fixture returns a `PiAgent`, or a function without arguments that builds one. `PiAgent` describes the run: `cwd` (required), `provider`, `model`, `thinking`, `tools`, `skills`, `extensions`, `system_prompt`, `append_system_prompt`, `agent_dir`, `approve`, `env`, `executable` and `timeout_s`. The adapter tells a `PiAgent` from a function with `isinstance`.

```python
import pytest
from pytest_agent_bdd.integrations.pi import PiAgent


@pytest.fixture
def agent_under_test(tmp_path):
    return PiAgent(cwd=tmp_path, tools=["read", "grep", "find", "ls"], skills=["skills/my-skill"])
```

Each run starts `pi --mode json` once, with `--no-session`, `--offline` and `--no-approve`, so no session is stored, no catalog is refreshed and no project extension is loaded unless you set `approve=True`. Set `agent_dir` to a dedicated folder to keep your own `~/.pi/agent` settings, skills and extensions out of the test. Credentials come from the provider's environment variable.

Tool calls are read from the `tool_execution_start` and `tool_execution_end` events, paired by `toolCallId`; a result with `isError` sets `ToolCall.error`. The output is the text of the last assistant message. Token usage, cost (when Pi prices the model) and the number of model requests go to `metadata`. A run is reported as failed when Pi is missing, exits with an error, times out, never emits `agent_settled`, emits an invalid record, or ends on a model error, an abort or a truncated answer. Pi exits with status 0 after a failed model call, so the adapter reads the stop reason of the last message. Streamed deltas, reasoning blocks and the system prompt are not part of the trace.

Pi has no sandbox: its tools run with your permissions, and a scenario that allows `bash` or `write` really runs them. Use a throwaway `cwd` such as `tmp_path`, restrict `tools`, and run CI in a container.

To test without a model, serve a scripted OpenAI-compatible endpoint (see `tests/pi_server.py`), declare it in `agent_dir/models.json`, or point `executable` at a script that replays recorded JSON lines.

## Next steps
Subclass `AdapterContract` in a test module and provide four fixtures:

```python
import pytest
from pytest_agent_bdd import AdapterContract


class TestMyAdapterContract(AdapterContract):
    @pytest.fixture
    def adapter(self):
        return MyAdapter(build_my_agent())  # a fresh adapter for each test

    @pytest.fixture
    def succeeding_input(self):
        return "an input the agent handles"

    @pytest.fixture
    def failing_input(self):
        return "an input that makes the agent fail"

    @pytest.fixture
    def tool_calling_input(self):
        return "an input that makes the agent call at least two tools"
```

The suite checks that:

- `run()` returns an `AgentExecution`.
- Agent failures are reported through `status` and `error` instead of being raised.
- `succeeded` agrees with `status` and `error`.
- Tool calls keep their invocation order and arguments.
- Trace entries are dicts with an `event` key.
- Nothing leaks from one run to the next.

Framework-specific expectations, such as node names or streaming, stay in your own tests. The suite must pass before a pull request for a new adapter is reviewed.
