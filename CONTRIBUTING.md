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

## Ownership

Each integration has a maintainer who makes implementation decisions within the adapter
contract. Major design decisions are discussed openly in issues; see
[docs/architecture.md](docs/architecture.md).
