# AGENTS.md — pytest-agent-bdd

**pytest-agent-bdd** is a pre-alpha Python library for behavioral acceptance testing of AI agents using Gherkin and pytest. It lets engineers write Gherkin scenarios that assert on agent outputs, tool calls, execution order, and custom judge evaluations — within standard pytest workflows.

Status: `0.1.0.dev1` — the API is being designed in the open.

## Repository layout

```text
pytest-agent-bdd/
├── src/pytest_agent_bdd/   # the package (src layout)
│   ├── plugin.py           # pytest plugin entry point
│   ├── steps.py            # built-in Gherkin steps
│   ├── adapters.py         # CallableAdapter and base adapter interface
│   ├── contract.py         # AdapterContract: reusable test suite for adapter authors
│   ├── assertions.py       # assert_tool_called, assert_called_before, etc.
│   ├── models.py           # AgentExecution, ToolCall, Judgment pydantic models
│   ├── judges/             # judge contract and built-in judges
│   ├── integrations/       # framework adapters (langgraph, openai-agents, crewai)
│   └── validation/         # judge validation logic (accuracy, F1, kappa)
├── examples/
│   └── customer-support/   # runnable end-to-end example (no API key needed)
├── tests/                  # pytest suite
├── docs/                   # VitePress site: guides, design docs, generated reference
├── scripts/                # generate_reference.py (API reference from docstrings)
├── pyproject.toml          # metadata, deps, entry points (hatchling, tag-driven)
└── CHANGELOG.md            # unreleased changes tracked here
```

## Documentation site

The site in `docs/` is built with VitePress. The API reference `docs/reference.md` is generated from docstrings and not committed.

```shell
$ pip install -e ".[docs]"
$ python scripts/generate_reference.py
$ npm ci
$ npm run dev      # hot reload at localhost:5173/pytest-agent-bdd/
$ npm run build    # fails on dead links
$ npm run preview
```

## Development conventions

- **Python 3.10+**, 100-character lines, Ruff for linting and formatting.
- **Pydantic v2 `BaseModel`** for all data classes — no `@dataclass`.
- **`X | None`, never `Optional[X]`**.
- **src layout** — package lives in `src/pytest_agent_bdd/`; do not flatten it.
- **Tag-driven releases** — version comes from the git tag via hatchling; no checked-in version string. Record changes in `CHANGELOG.md` under `## Unreleased`.
- **Framework integrations are lazy extras** — core imports no agent framework; integrations load via `pytest_agent_bdd.integrations.load_adapter()`.
- **Judges must be validated** — a judge that returns well-formed judgments is not necessarily reliable; validate against human-labelled JSONL before trusting verdicts.

## Git workflow

- Never auto-commit or auto-stage — stage specific files only.
- Always load the `write-git-commit` skill before committing — it drafts the message, shows it, and waits for approval.
- Tag-driven releases: push a `vYYMMDD` tag to publish to PyPI; record changes in `CHANGELOG.md` under `## Unreleased` first.

## Running tests and checks

```shell
$ pip install -e ".[dev]"
$ pytest                          # core tests + customer-support example
$ ruff check src/ tests/          # lint
$ ruff format src/ tests/         # format
```

## Key design rules

- Agent failures surface through `status`/`error` on `AgentExecution` — never raise from an adapter.
- Every judgment is validated against the judge contract (types, score and confidence in [0, 1], non-empty reason); a malformed judgment fails loudly.
- All fixtures are function-scoped — executions, tool calls and state never leak between scenarios.
- Third-party adapters register under the `pytest_agent_bdd.integrations` entry-point group.
