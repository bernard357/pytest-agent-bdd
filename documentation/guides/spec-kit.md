# From a Spec Kit spec to executable scenarios

Spec Kit writes the intent of a feature into `specs/NNN-<short-name>/spec.md`: prioritized user stories, numbered acceptance scenarios, `FR-xxx` requirements. pytest-agent-bdd runs the behaviour of an agent against Gherkin scenarios. The two compose: the skills in `skills/` turn the first into the second, so a spec you already wrote becomes an acceptance suite that breaks the build.

__What you need to know.__ A scenario is a short test written in Gherkin, made of steps that start with Given, When or Then. Spec Kit is GitHub's toolkit for specification-driven development: its commands produce Markdown artefacts (`spec.md`, `plan.md`, `tasks.md`) but no executable tests — its gates check documents. See the [Gherkin workbook](../gherkin-workbook.md) for the format and [Getting started](../getting-started.md) for a first test.

## The skills

| Skill | Kind | What it does |
| --- | --- | --- |
| `gherkin-workflows` | router | Entry point for any feature-file work the agent does; routes to the companions below |
| `gherkin-from-spec-kit` | companion | Reads `spec.md` and drafts one `.feature` file per user story into `features/`, tagged with `@FR-xxx` |
| `gherkin-scaffold-steps` | companion | Matches drafted steps against step definitions, reports the missing ones and scaffolds pytest-bdd stubs |

The skills are [Agent Skills](https://agentskills.io/specification): `SKILL.md` files an agent reads when invoked. The companions are written to be invoked by a person (`/gherkin-from-spec-kit`), because a human gate is the point of the extraction — the same doctrine Spec Kit applies to its own checklists.

## Install the skills into a Spec Kit project

Copy the skill folders into a directory your agent discovers. OpenCode reads `.claude/skills` and `.agents/skills`; Claude Code reads `.claude/skills`; Copilot reads `.github/skills`:

```shell
$ mkdir -p .agents/skills
$ cp -r <path-to>/pytest-agent-bdd/skills/gherkin-* .agents/skills/
```

The same loop ships as a Spec Kit extension from `extension/`: from the root of a clone of
this repository, `specify extension add --dev ./extension` (or `specify extension add gherkin
--from <release-zip>` once packaged) registers the commands `speckit.gherkin.draft` and
`speckit.gherkin.scaffold`, rendered into each integration's native form. The folder README
lists both install routes.

## The loop: draft, scaffold, run

```mermaid
flowchart LR
    S[specs/NNN/spec.md] --> D[gherkin-from-spec-kit]
    D --> F[features/*.feature]
    F --> G[gherkin-scaffold-steps]
    G --> R[missing-step report and stubs]
    R --> T[pytest with pytest-agent-bdd]
```

1. Run `/speckit.specify` (and `/speckit.clarify` until the spec is settled), and commit the `specs/NNN-<short-name>/` folder.
2. Invoke `gherkin-from-spec-kit`: it drafts one feature file per user story, with a `# Source:` header and `@FR-xxx` tags. Ambiguous areas — those carrying `[NEEDS CLARIFICATION]` — come back as `# TODO` comments, never as invented steps.
3. Invoke `gherkin-scaffold-steps`: it reports steps with no definition and scaffolds failing stubs, so nothing passes silently.
4. Fill the stubs with the built-in steps' assertions (`assert_tool_called`, ordering, budgets), bind the world, and run `pytest`.

The loop reopens on every clarify pass: redraft after the spec changes, and diff — the drafted files are yours to curate.

## What the draft looks like

From an acceptance scenario of the template form:

```markdown
1. **Given** an authenticated administrator, **When** they suspend an account inactive for more than 90 days, **Then** the account status becomes "suspended" [FR-006]
```

the draft skill produces a scenario tagged for traceability, preferring the wording of steps that already exist in the project:

```gherkin
# Source: specs/002-account-admin/spec.md
@FR-006
Scenario: Suspend an inactive account
  Given an authenticated administrator
  When they suspend an account inactive for more than 90 days
  Then the account status becomes "suspended"
```

A worked example, from a real spec to a passing suite, is in `fixtures/spec-kit/crm/`: a
Spec Kit-shaped `spec.md` of the customer-support example agent, its expected drafts in
`expected/`, and a runnable offline binding in `demo/`
(`pytest fixtures/spec-kit/crm/demo -q`). The verbatim upstream template lives in
`fixtures/spec-kit/reference/`, so the mapping can be re-checked against Spec Kit releases.

## Traceability and markers

- `@FR-xxx` tags make coverage filterable: `pytest -m FR-001` (pytest-bdd turns each tag into a
  marker; dashes work). If the project runs `--strict-markers`, register each drafted tag — in
  `[tool.pytest.ini_options]` or dynamically in `pytest_configure` — `gherkin-scaffold-steps`
  shows both.
- The `# Source: specs/NNN-<short-name>/spec.md` header survives the ephemeral spec folder: Spec Kit deletes or regenerates specs; the feature file stays as the durable, executable memory of the intent.

## The boundary of the Spec Kit extension

The Spec Kit extension in `extension/` packages **only** the two companions, as commands
`speckit.gherkin.draft` and `speckit.gherkin.scaffold`. The selection rule: a skill belongs
in the extension only if its input is a Spec Kit artefact or the immediate output of a skill
that reads one. The `gherkin-workflows` router stays on this side — it only makes sense where
the whole family is installed. Its command files are generated from the skills by
`scripts/build_extension.py`; edit the `SKILL.md`, never the `extension/` output.

## Limits

- The draft is a first version to review, not a generated test suite to trust blindly: the skill quotes the spec, never completes it.
- `plan.md` and `tasks.md` are read for context only; behaviour comes from `spec.md` alone, the one artefact Spec Kit makes mandatory.
- Success criteria (`SC-xxx`) describe product outcomes, not agent behaviour, and are not drafted.
