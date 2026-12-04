---
name: gherkin-workflows
description: >
  Entry point for all Gherkin work on feature files and for drafting Spec Kit
  specs from existing prose — importing a backlog into specs, drafting scenarios from a
  specification, binding steps, scaffolding step definitions, reviewing scenarios. Use
  whenever a task touches .feature files or turns prose intent into executable scenarios.
  Triggers: gherkin, feature file, scenario, draft scenarios, spec to feature, importer,
  backlog to spec, docs and issues to spec, acceptance criteria, step definitions,
  scaffold steps.
---

# Gherkin workflows

Route feature-file work to the right companion skill. Do not do the work here: read the
companion, then follow it. This family covers Gherkin as a way to specify features; other
specification notations are out of scope.

## Companions

| Task at hand | Companion | Invocation |
| --- | --- | --- |
| Draft `specs/NNN-<short-name>/spec.md` from documentation and GitHub issues | `spec-kit-from-backlog` | user-invoked — the drafted specs are for review |
| Draft `.feature` files from a Spec Kit `spec.md` | `gherkin-from-spec-kit` | user-invoked — a human gate is the point |
| Match drafted steps against definitions, report and stub the missing ones | `gherkin-scaffold-steps` | user-invoked |

## Reserved for future companions

Not implemented yet — if the task matches, say so instead of improvising. Source→spec
import is no longer on this list: it is implemented by the `spec-kit-from-backlog` companion
above, and its output feeds `gherkin-from-spec-kit`.

- Scenario review: ambiguity, duplication and testability of drafted scenarios
- Step coverage: which requirements no scenario tags, which steps no scenario uses
- Pass-rate tuning: choosing `n times` and thresholds for stochastic agents
- Cassette flows: recording live runs and wiring replay into CI

## House rules for every companion

- Feature files are drafts to curate, never generated code to trust blindly.
- Never invent behaviour: an area the specification marks ambiguous stays a `# TODO`
  comment, never a guessed step.
- Reuse the wording of step definitions that already exist in the project before
  coining new phrasing.
- Every drafted file keeps a `# Source:` header pointing at the artefact it came from.
