# AGENTS.md — pytest-agent-bdd

**pytest-agent-bdd** is a pre-alpha Python library for behavioral acceptance testing of AI agents using Gherkin and pytest. It gives engineers a narrow, human-owned contract that verifies what an agent actually does - outputs, tool calls, execution order, budgets and custom judge evaluations - inside standard pytest workflows, independently of the agent framework.

Status: pre-alpha — the API is being designed in the open.

## The Makefile is the toolbox

Drive common tasks through `make`; do not call the underlying tools directly. Run `make` without arguments to list the targets.

| Target | Action |
| --- | --- |
| `make setup` | Sync the environment with `uv` (`uv sync`), installing the `dev` and `docs` dependency groups |
| `make lint` | Ruff check and Ruff format check, the documentation structure and the skills front matter, as CI does |
| `make format` | Format Python code with Ruff |
| `make test` | Run the pytest suite |
| `make coverage` | Run the pytest suite and report the coverage of `src/` |
| `make test-wip` | Run only the tests marked `wip` (the TDD loop) |
| `make test-puppets` | Run every puppet scripted, then replayed from its cassettes |
| `make record-puppets` | Run every puppet on Amazon Bedrock with `--agent-record` (needs AWS credentials) |
| `make build` | Build the wheel and sdist (version from the git tag) |
| `make package-extension` | Zip the Spec Kit extension into `dist/agent-bdd-<version>.zip`, stamped with the package version |
| `make build-documentation` | Generate the API reference and build the VitePress site |
| `make serve-documentation` | Generate the API reference and serve the site with hot reload |
| `make clean` | Remove build artifacts and caches |
| `make rebase` | Rebase local commits onto `main` on the git remote |
| `make push` | Rebase, then push |

Requirements: Python 3.10+, [`uv`](https://docs.astral.sh/uv/), and Node.js for the documentation site.

## Repository layout

```text
pytest-agent-bdd/
├── src/pytest_agent_bdd/   # the package (src layout)
│   ├── plugin.py           # pytest plugin entry point
│   ├── steps.py            # built-in Gherkin steps
│   ├── adapters.py         # CallableAdapter and base adapter interface
│   ├── cassettes.py        # cassette files for recording and replaying agent executions
│   ├── contract.py         # AdapterContract: reusable test suite for adapter authors
│   ├── assertions.py       # assert_tool_called, assert_called_before, etc.
│   ├── models.py           # AgentExecution, ToolCall, Judgment dataclasses
│   ├── judges/             # judge contract and built-in judges
│   ├── integrations/       # framework adapters (langgraph, openai-agents, strands, pydantic-ai, pi)
│   └── validation/         # judge validation logic (accuracy, F1, kappa)
├── examples/
│   ├── customer-support/   # runnable end-to-end example (no API key needed)
│   ├── langgraph/          # LangGraph example, with recorded cassettes
│   └── pi/                 # Pi example (needs the pi program)
├── fixtures/               # test data (see its README)
│   └── puppet/             # the puppet contract: .feature files, worlds, skill
├── judges/                 # one folder per judge: src/ (rule-based and Bedrock variants), test/ and cassettes
├── puppets/                # one folder per framework implementation of the puppet
│   ├── common/             # shared by every puppet: world, tool logic, scripted decisions, steps
│   ├── langgraph/          # src/ (agent) and test/ (bindings and tests), scripted chat model
│   └── pydantic-ai/        # src/ (agent) and test/ (bindings and tests), scripted model
├── tests/                  # pytest suite
├── documentation/          # VitePress site: guides, design docs, generated reference
├── skills/                 # agent skills shipped with the project (gherkin-workflows router and companions)
├── extension/              # Spec Kit extension package, generated from skills/ by scripts/build_extension.py
├── .specify/               # Spec Kit process layer: constitution, templates, scripts, extension registry (CLI-managed)
├── .opencode/commands/     # /speckit.* commands rendered for OpenCode, core plus the agent-bdd extension (CLI-managed)
├── scripts/                # repository helpers: reference generator, docs and skills checkers, extension builder
├── Makefile                # the single toolbox
├── pyproject.toml          # metadata, deps, entry points (hatchling and hatch-vcs, tag-driven)
└── CHANGES.md              # pending and released changes, one section per tag
```

The repository dogfoods the process layer it tests: `/speckit.*` commands run here through the extension installed from `extension/` (`specify extension add --dev ./extension`). Per the constitution (`.specify/memory/constitution.md`), `specs/NNN-<short-name>/` are ephemeral working documents, gitignored and never shipped; `fixtures/` and the pytest suite remain the executable truth.

## Documentation site

The site in `documentation/` is built with VitePress. The API reference `documentation/reference.md` is generated from docstrings and not committed. `make build-documentation` generates it and builds the site (fails on dead links); `make serve-documentation` serves it with hot reload at `localhost:5173/pytest-agent-bdd/`.

## Development conventions

- **Python 3.10+**, 100-character lines, Ruff for linting and formatting.
- **Standard-library dataclasses** for all data classes (`frozen=True` for value objects) — no Pydantic in the core; serialization goes through `to_dict()` / `from_dict()`.
- **`X | None`, never `Optional[X]`**.
- **TDD with `wip`** — put `pytestmark = pytest.mark.wip` in impacted test files, or `@wip` on impacted scenarios in `.feature` files, run `make test-wip`, and remove the marks once green. CI fails when a mark is left in `tests/`, `examples/` or `src/`. Markers are strict: declare a new one in `[tool.pytest.ini_options]`.
- **src layout** — package lives in `src/pytest_agent_bdd/`; do not flatten it.
- **Tag-driven releases** — CalVer `vYYMMDD` tags (a second release of the day is `vYYMMDD.HHMMSS`); the version comes from the git tag via hatch-vcs, with no checked-in version string. Never edit `CHANGES.md` during feature work: it is written at release time only, with the `release-github-version` skill, from the commit history; put upgrade steps and breaking changes in the commit body. `make version` prints the computed version.
- **Test data lives in `fixtures/`** — data that is recorded, replayed, shared by several tests or longer than a few lines goes to `fixtures/<topic>/`; templated or short data stays inline, and example data stays in its example. See `fixtures/README.md`.
- **Framework integrations are lazy extras** — core imports no agent framework; integrations load via `pytest_agent_bdd.integrations.load_adapter()`.
- **Judges must be validated** — a judge that returns well-formed judgments is not necessarily reliable; validate against human-labelled JSONL before trusting verdicts.
- **Skill front matter is folded** — write `description: >` and indent the text; a plain scalar whose indented continuation carries `: ` (as in `Triggers: gherkin`) does not parse, and loaders then drop the skill without saying so. `make lint-skills` enforces it, with `name` equal to the folder and a description of at most 1024 characters.

## Git workflow

- Ticket provider: GitHub. File and track work as GitHub issues in this repository (`gh issue`).
- Never auto-commit or auto-stage — stage specific files only.
- Always load the `write-git-commit` skill before committing — it drafts the message, shows it, and waits for approval.
- Tag-driven releases: push a `vYYMMDD` tag to publish to PyPI; `CHANGES.md` is updated by the release, with the `release-github-version` skill. The same tag runs `deploy-release.yml`, which releases the Spec Kit extension as `agent-bdd-v<YY.MM.DD>` with a drafted catalog submission; a manual run of that workflow with the tag files the submission in github/spec-kit with the `SPECKIT_SUBMISSION_TOKEN` secret.

## Running tests and checks

```shell
$ make setup      # uv sync: the dev group, plus the docs group
$ make test       # core tests + customer-support example
$ make coverage   # the same suite, with a coverage report of src/
$ make test-wip   # only the tests marked wip
$ make lint       # Ruff lint and format check
$ make format     # apply Ruff formatting
```

## Key design rules

- The gate sits outside the loop: a behavioral contract is CI-enforced in pre-production, narrow and owned by humans (the coding agent must not edit it), and independent of the agent harness. Specs constrain generation; tests generated from the same spec are not a gate. The [Specs constrain generation](https://boringsteps.org/specs-constrain-generation) post is the backbone of the motivation.
- Agent failures surface through `status`/`error` on `AgentExecution` — never raise from an adapter.
- Every judgment is validated against the judge contract (types, score and confidence in [0, 1], non-empty reason); a malformed judgment fails loudly.
- All fixtures are function-scoped — executions, tool calls and state never leak between scenarios.
- Third-party adapters register under the `pytest_agent_bdd.integrations` entry-point group.
