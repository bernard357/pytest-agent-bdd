---
sidebar_label: From a Spec Kit spec
---
# From intent to executable scenarios

This guide exists because of a common-cause failure: a spec constrains generation, and when the code and the tests come from the same spec, a gap in it passes through both. A drafted feature file is an input to a person's contract, never the contract itself: the agent drafts and scaffolds, a person decides which scenarios form it and owns the result. The [workbook](pytest-agent-bdd-workbook.md) develops the argument.

A brownfield project already carries its intent in documentation pages and GitHub issues. The skills in `skills/` bridge that prose to an executable suite: `spec-kit-from-backlog` drafts a Spec Kit spec from the backlog, `gherkin-from-spec-kit` turns an accepted spec into feature files, and pytest-agent-bdd runs the behaviour of an agent against those scenarios. Spec Kit writes intent into `specs/NNN-<short-name>/spec.md`: prioritized user stories, numbered acceptance scenarios, `FR-xxx` requirements — its gates check documents, not behaviour.

__What you need to know.__ A scenario is a short test written in Gherkin, made of steps that start with Given, When or Then. Spec Kit is GitHub's toolkit for specification-driven development: its commands produce Markdown artefacts (`spec.md`, `plan.md`, `tasks.md`) but no executable tests — its gates check documents. See the [Gherkin workbook](gherkin-workbook.md) for the format and [Getting started](getting-started-guide.md) for a first test.

## The skills

| Skill | Kind | What it does |
| --- | --- | --- |
| `gherkin-workflows` | router | Entry point for feature-file and source→spec work the agent does; routes to the companions below |
| `spec-kit-from-backlog` | companion | Sweeps documentation pages and GitHub issues, drafts one `specs/NNN-<short-name>/spec.md` per inferred feature and an `import-report.md` |
| `gherkin-from-spec-kit` | companion | Reads `spec.md`, sorts its acceptance items, drafts those about the agent into `features/`, one file per journey, tagged with `@FR-xxx`, and lists the others as unit tests to write |
| `gherkin-scaffold-steps` | companion | Matches drafted steps against step definitions, reports the missing ones and scaffolds pytest-bdd stubs |
| `gherkin-verify-coverage` | companion | Reports the `FR-xxx` requirements of `spec.md` that no scenario and no unit test cites, and the citations that point at no requirement |

The skills are [Agent Skills](https://agentskills.io/specification): `SKILL.md` files an agent reads when invoked. The companions are written to be invoked by a person (`/spec-kit-from-backlog`, `/gherkin-from-spec-kit`), because a human gate is the point of the extraction — the same doctrine Spec Kit applies to its own checklists. The importer drafts specs for review: it never runs `plan` or `tasks`, never touches code, and quotes sources instead of inventing requirements.

## Install the skills into a Spec Kit project

Copy the skill folders into a directory your agent discovers. OpenCode reads `.claude/skills` and `.agents/skills`; Claude Code reads `.claude/skills`; Copilot reads `.github/skills`:

```shell
$ mkdir -p .agents/skills
$ cp -r <path-to>/pytest-agent-bdd/skills/gherkin-* \
      <path-to>/pytest-agent-bdd/skills/spec-kit-from-backlog .agents/skills/
```

The same loop ships as a Spec Kit extension. Install the archive of a release into a Spec
Kit project:

```shell
$ specify extension add agent-bdd --from https://github.com/bernard357/pytest-agent-bdd/releases/download/agent-bdd-v<YY.MM.DD>/agent-bdd-<YY.MM.DD>.zip
```

It registers the commands `speckit.agent-bdd.draft`, `speckit.agent-bdd.scaffold` and
`speckit.agent-bdd.verify`, rendered into each integration's native form. The commands need
Python 3.10 or later and pytest-agent-bdd 261205 or later in the project, as the manifest
declares under `requires.tools`. The extension takes
the CalVer of the package spelled `YY.MM.DD`, so the release `v261210` ships
`agent-bdd-26.12.10.zip`. `specify extension search agent-bdd` finds it once it is listed in
the Spec Kit community catalog, but that catalog is discovery-only by design: installing
still takes `--from <url>`. Contributors install from a clone instead, with
`specify extension add --dev ./extension` at the root of this repository. The
[extension README](https://github.com/bernard357/pytest-agent-bdd/blob/main/extension/README.md)
lists both routes and the release process.

## The loop: import, draft, scaffold, run

```mermaid
flowchart LR
    B[docs + GitHub issues] --> I[spec-kit-from-backlog]
    I --> S[specs/NNN/spec.md]
    I --> P[import-report.md]
    S --> D[gherkin-from-spec-kit]
    D --> F[features/*.feature]
    F --> G[gherkin-scaffold-steps]
    G --> R[missing-step report and stubs]
    R --> T[pytest with pytest-agent-bdd]
    F --> V[gherkin-verify-coverage]
    V --> C[uncovered and orphan ids]
```

1. If the intent already exists as prose, invoke `/spec-kit-from-backlog` first. Point it at an explicit list of documents and issues, accept or clarify the drafted specs, and keep the `import-report.md` as the audit of what was ingested and skipped. Otherwise write a spec from scratch with `/speckit.specify`.
2. Run `/speckit.clarify` until the spec is settled, and commit the `specs/NNN-<short-name>/` folder.
3. Invoke `gherkin-from-spec-kit`. A scenario needs an agent in the loop, so it first shows which acceptance items are about the agent and which ones a unit test can check, and waits for your choice. Then it drafts one feature file per journey, or extends the one that exists, with a `# Source:` header and `@FR-xxx` tags. Ambiguous areas — those carrying `[NEEDS CLARIFICATION]` — come back as `# TODO` comments, never as invented steps.
4. Invoke `gherkin-scaffold-steps`: it reports steps with no definition and scaffolds failing stubs, so nothing passes silently.
5. Fill the stubs with the built-in steps' assertions (`assert_tool_called`, ordering, budgets), bind the world, and run `pytest`.
6. Invoke `gherkin-verify-coverage` whenever feature files or the spec change: it lists the requirements that nothing cites any more, and the citations left behind by a renumbered requirement.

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
`fixtures/spec-kit/backlog/` is the upstream half: two issues and a documentation page
with the spec and import report the importer must draft from them.

The importer drafts one spec per inferred feature, not per source: several issues that
describe one feature merge into one spec naming every origin. It writes `FR-xxx` ids
in the `### Functional Requirements` list and on the scenarios they cover, and it
leaves `[NEEDS CLARIFICATION]` markers wherever a source is vague. Its
`specs/import-report.md` lists every source ingested and every source skipped with the
reason, so a reviewer can audit the sweep. The drafted spec uses the same anchors as a
spec written by `/speckit.specify`, so `gherkin-from-spec-kit` needs no change.

## Traceability and markers

- `@FR-xxx` tags make coverage filterable: `pytest -m FR-001` (pytest-bdd turns each tag into a
  marker; dashes work). If the project runs `--strict-markers`, register each drafted tag — in
  `[tool.pytest.ini_options]` or dynamically in `pytest_configure` — `gherkin-scaffold-steps`
  shows both.
- Coverage is a set difference, not a judgement: `python -m pytest_agent_bdd.spec_coverage
  specs/NNN-<short-name>/spec.md features/` compares the requirements the spec defines with
  the tags of the feature files, and exits with 1 on a gap, so it can also run in CI. A tag
  on a `Feature:`, `Rule:` or `Examples:` block covers every scenario below it, and a
  requirement whose definition still carries `[NEEDS CLARIFICATION]` is reported apart, not
  as a gap.

  ```text
  specs/003-order-status/spec.md — 4 requirements, 2 feature files
  covered: 2
    FR-001  order-status.feature: Look up a shipped order
    FR-002  unknown-orders.feature: Report an order that does not exist
  uncovered: 1
    FR-003
  awaiting clarification: 1
    FR-004
  orphan tags: 1
    @FR-009  order-status.feature: Report an unknown order
  ```
- A requirement that needs no agent is checked by a unit test. The test names it with
  `@pytest.mark.requirement("003-order-status", "FR-003")`, with the folder of the spec, and
  `--tests tests/` counts it as covered. The plugin registers the mark.
- The `# Source: specs/NNN-<short-name>/spec.md` header survives the ephemeral spec folder: Spec Kit deletes or regenerates specs; the feature file stays as the durable, executable memory of the intent.

## The boundary of the Spec Kit extension

The Spec Kit extension in `extension/` packages **only** the three companions that read Spec Kit
artefacts, as commands `speckit.agent-bdd.draft`, `speckit.agent-bdd.scaffold` and
`speckit.agent-bdd.verify`. The selection rule: a skill belongs
in the extension only if its input is a Spec Kit artefact or the immediate output of a skill
that reads one. `spec-kit-from-backlog` stays on this side: its input is prose and GitHub
issues, not a Spec Kit artefact, and its output is consumed by the existing `draft` command.
The `gherkin-workflows` router stays on this side too — it only makes sense where the whole
family is installed. The extension's command files are generated from the skills by
`scripts/build_extension.py`; edit the `SKILL.md`, never the `extension/` output.

## How this compares with spec-kit-bdd

[spec-kit-bdd](https://github.com/RSginer/spec-kit-bdd) is another Spec Kit extension that turns specs into Gherkin, with the commands `speckit.bdd.scenarios`, `speckit.bdd.scaffold` and `speckit.bdd.verify`. Both start from the acceptance scenarios of `spec.md` and scaffold failing steps before implementation; they differ in what they target.

- __Target.__ spec-kit-bdd serves any application — REST, GraphQL, CLI, library or UI — and scaffolds steps in Python, JavaScript, Ruby, Java or C#, with no runtime of its own. The `agent-bdd` extension serves AI agents tested with pytest, and binds steps to the built-in steps of pytest-agent-bdd: tool calls, ordering, budgets, judges.
- __Drafting.__ spec-kit-bdd adds edge, error and data-driven scenarios of its own. The `agent-bdd` extension drafts one scenario per acceptance item and leaves `[NEEDS CLARIFICATION]` areas as `# TODO` comments.
- __Coverage.__ spec-kit-bdd numbers requirements itself and matches them to scenarios by meaning. The `agent-bdd` extension reuses the spec's own `FR-xxx` ids as tags, so its check is exact and repeatable.

Pick spec-kit-bdd for a general application, and this extension for an agent. The two can be installed side by side, but both write to `features/`: use one of them per spec.

## Next steps
- Compare how other steering methodologies handle the same question with [Steering methodologies](steering-methodologies-guide.md): Spec Kit, AWS AI-DLC and BMAD on one grid.
- The draft is a first version to review, not a generated test suite to trust blindly: the skill quotes the spec, never completes it.
- `plan.md` and `tasks.md` are read for context only; behaviour comes from `spec.md` alone, the one artefact Spec Kit makes mandatory.
- Success criteria (`SC-xxx`) describe product outcomes, not agent behaviour, and are not drafted.
