# Spec Kit fixtures

Test data for the source→spec→feature skills (`skills/spec-kit-from-backlog`,
`skills/gherkin-from-spec-kit`, `skills/gherkin-scaffold-steps` and
`skills/gherkin-verify-coverage`), kept so the mapping can
be replayed and iterated over time.

| Folder | Content |
| --- | --- |
| `backlog/` | Two GitHub issue bodies and one documentation page, with the spec and `import-report.md` the importer must draft from them; replayed by `tests/test_spec_kit_from_backlog.py` |
| `crm/spec.md` | A spec written in authentic Spec Kit shape: 3 prioritized user stories, 8 `FR-xxx` requirements, numbered Given/When/Then acceptance scenarios, edge cases, one `[NEEDS CLARIFICATION]` marker |
| `crm/expected/` | The drafted feature files — one per user story — with the `# Source:` header, `@FR-xxx` tags and the untouched `# TODO` |
| `crm/demo/` | A runnable micro-project: binds `expected/` to the customer-support example agent and runs it offline |
| `coverage/` | A small spec and two feature files with one gap of each kind — uncovered, awaiting clarification, orphan tag — for `tests/test_spec_coverage.py` |
| `reference/spec-template.md` | The verbatim upstream Spec Kit spec template, copied from `github/spec-kit` (main branch, Dec-2026) |

## Replaying the draft

The importer contract is pinned by `tests/test_spec_kit_from_backlog.py`: it checks the
drafted spec in `backlog/expected/` against the anchors recorded in the extraction skill's
reference, and checks that the import report accounts for every source. Run it with
`make test`.

The demo mirrors the issue's demonstration: drafted scenarios, the real example agent, no
API key. Run it from the repository root:

```shell
$ pytest fixtures/spec-kit/crm/demo -q
```

Seven scenarios pass; `pytest -m "FR-004" fixtures/spec-kit/crm/demo` selects exactly one,
which shows the tag-based traceability working end to end.

## Updating the reference

The upstream template churns with Spec Kit releases. To refresh the reference and check
the skill's anchors for drift:

```shell
$ curl -s -o fixtures/spec-kit/reference/spec-template.md \
    https://raw.githubusercontent.com/github/spec-kit/main/templates/spec-template.md
$ git diff fixtures/spec-kit/reference/
```

If the diff moves the anchors recorded in
`skills/gherkin-from-spec-kit/references/spec-kit-template.md`, update that reference and,
when shapes changed, the skill. Note: the `lean` preset replaces the five core commands
only, never `spec-template.md`, so free-form specs come from lean's looser prompt, not
from a different template.
