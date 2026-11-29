# Contributing

Thanks for your interest. The most valuable contributions right now are framework adapters,
realistic examples, and feedback from people testing real agents.

## Development setup

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest          # unit tests + the customer-support example
ruff check . && ruff format --check .
```

## Documentation site

```bash
pip install -e ".[docs]"
python scripts/generate_reference.py   # writes docs/reference.md from docstrings
npm ci
npm run dev                            # or: npm run build
```

## Ground rules

- The core never imports an agent framework. Framework code lives in
  `src/pytest_agent_bdd/integrations/<name>.py`, guarded by `require_dependency(...)`, and its
  dependency is declared as an extra in `pyproject.toml`.
- Adapters return `AgentExecution` and report agent failures through `status`/`error`; they do
  not raise.
- Steps stay thin: put logic in `assertions`, `judges` or `validation`.
- Every behavioral failure message must be understandable without a debugger.
- Judge validation data must be human-labelled. Never generate gold labels with the judge
  being validated.

## Writing an adapter

1. Implement `run(input) -> AgentExecution` (see `integrations/langgraph.py`).
2. Register it in `BUILTIN_INTEGRATIONS`, or publish it from your own package under the
   `pytest_agent_bdd.integrations` entry-point group.
3. Add tests with a mocked or deterministic execution, and a runnable example.
4. Document what your adapter cannot capture (trace, state, tool results).
5. Run the shared contract suite against your adapter. Subclass `AdapterContract` in a test
   module and provide four fixtures:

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

   The suite checks that `run()` returns an `AgentExecution`, that agent failures are reported
   through `status` and `error` instead of being raised, that `succeeded` agrees with them,
   that tool calls keep their invocation order and arguments, that trace entries are dicts with
   an `event` key, and that nothing leaks from one run to the next. It must pass before a pull
   request is reviewed. Framework-specific expectations (node names, streaming) stay in your
   own tests.

## Ownership

Each integration has a maintainer who makes implementation decisions within the adapter
contract. Major design decisions are discussed openly in issues; see
[docs/architecture.md](docs/architecture.md).
