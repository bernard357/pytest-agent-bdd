---
name: spec-kit-from-backlog
description: >
  Draft Spec Kit specs from existing documentation pages and GitHub issues. Use
  when a brownfield repository already carries its intent in prose and someone wants one
  specs/NNN-<short-name>/spec.md per inferred feature, with an import report of what was
  ingested and skipped. Triggers: backlog to spec, docs and issues to spec, importer,
  retrofit existing features, spec-kit-from-backlog.
---

# Spec Kit from backlog

Turn existing prose into draft specs. You are a drafter, not an author: every requirement
and scenario traces to a named source, and what the sources leave unclear stays unclear.
The specs are for human review — feed accepted ones to `gherkin-from-spec-kit`.

Read the section anchors from the sibling skill
`gherkin-from-spec-kit/references/spec-kit-template.md` when it is installed. The draft must
use the same anchors a `/speckit.specify` spec uses, so the extraction skill needs no change:

- `# Feature Specification: <NAME>` and `**Feature Branch**: \`NNN-<short-name>\``
- `## User Scenarios & Testing *(mandatory)*` containing
  `### User Story N - <Title> (Priority: PN)`
- `**Why this priority**:` and `**Independent Test**:` prose lines under each story
- `**Acceptance Scenarios**:` with numbered
  `1. **Given** …, **When** …, **Then** … [FR-xxx]` items
- `### Edge Cases` bullets
- `## Requirements *(mandatory)*` → `### Functional Requirements` with
  `- **FR-001**: System MUST …` definitions
- `## Success Criteria *(mandatory)*` → `### Measurable Outcomes`, then `## Assumptions`

## Steps

1. Ask for the source list when it is not given: documentation paths and either explicit
   issue numbers or a `gh` filter you write down in the report. Never assume a label such as
   `spec-candidate` exists, and never equate "closed" with "shipped" (see Rules).
2. Read every source in full. Record each source's path or issue number, then classify it:
   intent to draft, a non-intent page to skip (generated reference, bibliography, media),
   or an area with no agent behaviour to quote (suite layout, workflow file paths).
3. Infer features, not documents: issues and pages that describe the same feature merge
   into one spec. Name that spec `specs/NNN-<short-name>/spec.md` at the next free sequential
   `NNN` prefix under the target project's `specs/` folder; a collision takes the next
   number. Note the chosen prefix and the collision, if any, in the report.
4. Draft each spec with the anchors above. Open with a `**Sources**:` line that names every
   origin (issue numbers and document paths). Carry quoted message texts, field values, tool
   names and counts over verbatim. Write current paths into the draft even when a source
   cites a stale one, and note the normalization in the report.
5. Assign `FR-xxx` ids: keep ids a source already uses, otherwise mint sequential ones in the
   new spec. Define every id in `### Functional Requirements`, cite its source on the same
   bullet, and reference it inline on the scenario it covers. An id whose requirement is
   unclear gets a `[NEEDS CLARIFICATION: <question>]` on its definition and on an Edge Case
   bullet, and is drafted into no scenario.
6. Never guess. Wherever a source is vague, or an issue's Definition of done carries
   unfinished work, leave the exact marker
   `[NEEDS CLARIFICATION: <question>]` on the closest Edge Case bullet and FR definition.
   Say what the marker is about; do not answer it. Flag it for `/speckit.clarify`.
7. Do not draft structure-only content: a source that describes suite layout or a workflow
   file has no Gherkin equivalent. Skip the area and give the reason in the report.
8. Write `specs/import-report.md` in the format below. Every source in scope must appear as
   ingested or as skipped with a reason.
9. Report at the end: features drafted, sources ingested, sources skipped and why, markers
   left for clarify, and any free-form source you could not anchor. Suggest
   `gherkin-from-spec-kit` next; do not run it yourself.

## Output contract

| Artefact | Location | Required content |
| --- | --- | --- |
| Draft spec | `specs/NNN-<short-name>/spec.md` | The anchors above; a `**Sources**:` line naming every origin; prioritized user stories with numbered Given/When/Then items; `FR-xxx` ids defined and referenced inline; preserved clarification markers |
| Coverage report | `specs/import-report.md` | Sources ingested with the spec(s) they produced, specs drafted with their titles and sources, sources or areas skipped with a reason |

## Report format

```markdown
# Import report — <feature or sweep name>

**Run**: <date>, on <sources in scope>

## Sources ingested

| Source | Spec(s) | Note |
| --- | --- | --- |
| `issues/41-closed.md` | `specs/012-nightly-replay-digest/spec.md` | unchecked item → clarification |

## Features drafted

| Spec | Title | Sources |
| --- | --- | --- |
| `specs/012-nightly-replay-digest/spec.md` | Nightly replay digest | #41, doc page |

## Skipped sources

| Source / area | Reason |
| --- | --- |
| `issues/42-open-shipped.md` → "Release checklist" | Suite layout, no agent behaviour to quote |

## What the sweep got wrong or could not resolve

- <one line per finding, with the source that exposed it>
```

## Rules

- Quote, never invent: anything the sources leave ambiguous becomes a `[NEEDS CLARIFICATION]`
  marker for `/speckit.clarify`, never a guessed requirement.
- Closed does not mean finished: an issue can close with unchecked items whose work shipped.
  Draft from the tree, and mark the unfinished area for clarification if it matters.
- Open does not mean unfinished: work can be on `main` while the issue stays open. Filter by
  the source list you were given, not by state alone.
- Stale paths are common: quote the old path when a source uses it, but write the current
  path into any drafted artefact and record the change in the report.
- One feature, one spec: merge every source that describes it, and list all origins.
- Numbering takes the next free `NNN`; collisions and skipped reference pages go in the
  report.
- Read-only over sources: write only the draft specs and the report. Never run `plan`,
  `tasks`, `implement`, never change code or existing documents, and never edit a spec that
  came from `/speckit.specify`.
- The importer is a companion skill, not an extension command: its input is prose, so it
  falls outside the extension selection rule used by `speckit.agent-bdd.draft`.
