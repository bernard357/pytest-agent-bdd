# Contributing

Thanks for your interest. The most valuable contributions right now are framework adapters,
realistic examples, and feedback from people testing real agents.

## Development setup

```bash
make setup      # creates .venv with uv and installs the dev and docs extras
make test       # unit tests + the customer-support example
make coverage   # the same suite, with a coverage report of src/
make test-wip   # only the tests marked wip
make lint       # ruff check and ruff format --check
make format     # apply ruff formatting
```

Run `make` without arguments to list all targets.

While you work on a change, put `pytestmark = pytest.mark.wip` in the impacted test files, or `@wip` on the impacted scenarios of a `.feature` file, and run `make test-wip`. Remove the marks once the tests pass: CI fails when one is left in `tests/`, `examples/` or `src/`.

## Documentation site

```bash
make serve-documentation   # generates documentation/reference.md, then serves with hot reload
make build-documentation   # same generation, then a production build
```

## Ground rules

- The core never imports an agent framework. Framework code lives in
  `src/pytest_agent_bdd/integrations/<name>.py`, guarded by `require_dependency(...)`, and its
  dependency is declared as an extra in `pyproject.toml`. An extra and its adapter land in the
  same pull request: never declare an extra without an entry in `BUILTIN_INTEGRATIONS`.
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
[documentation/pytest-agent-bdd-design.md](documentation/pytest-agent-bdd-design.md).

## Releasing

Releases use CalVer. The version comes from the git tag, so nothing is edited to publish.

1. Record the changes under `## Pending` in `CHANGES.md`, then move them under a new
   `## vYYMMDD` section. The `release-github-version` skill does both.
2. Run `make version` to check the version computed from git.
3. Push an annotated tag named `vYYMMDD`. A second release on the same day is `vYYMMDD.HHMMSS`.
   The tag triggers `.github/workflows/deploy-pypi.yml`, which publishes to PyPI.
