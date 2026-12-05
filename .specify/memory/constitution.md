# pytest-agent-bdd Constitution

**Version**: 1.0.0 | **Ratified**: 2026-12-02 | **Last Amended**: 2026-12-02

## Core Principles

### I. The Makefile is the toolbox
Common tasks run through `make`; tools are never called directly. A capability that
does not fit a target is a gap in the toolbox, not a licence to bypass it.

### II. Standard library at the core
All data classes are stdlib dataclasses, `frozen=True` for value objects, serialized
through `to_dict()` / `from_dict()`. No Pydantic in the core. `X | None`, never
`Optional[X]`. Python 3.10+, 100-character lines, Ruff for lint and format.

### III. Adapters never raise
Agent failures surface through `status` / `error` on `AgentExecution`. A malformed
judgment, by contrast, fails loudly: every judgment is checked against the judge
contract (types, score and confidence in [0, 1], non-empty reason).

### IV. Framework-free core, lazy extras
The core imports no agent framework. Integrations load through
`pytest_agent_bdd.integrations.load_adapter()` and register under the
`pytest_agent_bdd.integrations` entry-point group.

### V. Validate the graders
A judge that returns well-formed judgments is not necessarily reliable: validate
against human-labelled JSONL before trusting verdicts. A PASS from an unvalidated
judge is not evidence.

### VI. TDD, tags, and traces
New behaviour enters through `pytestmark = pytest.mark.wip` and `make test-wip`, and
no `wip` mark survives into `tests/`, `examples/` or `src/`. Releases are CalVer
`vYYMMDD` tags; the version exists nowhere else; changes are recorded in `CHANGES.md`
under `## Pending`. Recorded data lives in `fixtures/<topic>/`, never inline when it
is long, shared or replayed. All fixtures are function-scoped.

## Spec-Driven Workflow

- `specs/NNN-<short-name>/` are ephemeral working documents; `features/` and
  `fixtures/puppet/` are the durable executable contracts. The spec layer feeds the
  Gherkin layer, never replaces it.
- The loop runs on this repository's own extension (#36, installed `--dev`):
  `/speckit.agent-bdd.draft` and `/speckit.agent-bdd.scaffold` are dogfood tools — if
  they break here, they ship broken everywhere.
- Gherkin is the epistemic breakthrough this project defends: the specification
  executes and breaks the build.

## Governance

This constitution supersedes preference: plans and tasks are evaluated against it,
and a violation enters the loop as a task. Principles II–V are invariant — an
adapter that raises or an unvalidated judge is a defect, not a trade-off. Amendments
require a version bump here, a matching change in `AGENTS.md`, and a CHANGES.md
entry at the next release.
