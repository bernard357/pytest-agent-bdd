# Writing an adapter

An adapter is the only boundary between the plugin and an agent framework. It runs the agent and translates the result into a normalized `AgentExecution`, so the same Gherkin scenario runs against any framework.

## The protocol

```python
class AgentAdapter(Protocol):
    def run(self, input: Any) -> AgentExecution: ...
```

An `AgentExecution` records the input, the output, the tool calls, the trace, the initial and final state, a `status`, an optional `error` and free-form `metadata`. See the [reference](../reference.md).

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

## Check your adapter with the contract suite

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
