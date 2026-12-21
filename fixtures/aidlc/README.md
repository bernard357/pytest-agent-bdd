# AI-DLC Inception sample

A hand-run of the AI-DLC Inception stages on the puppet purchasing assistant, kept as
evidence for the assessment in ticket #48.

## Provenance

| Field | Value |
| --- | --- |
| Methodology | AI-DLC (AI-Driven Development Lifecycle), [awslabs/aidlc-workflows](https://github.com/awslabs/aidlc-workflows) |
| Upstream commit | `1b0c78af6ea614f5972d8a4bb4ee3009613a57b7` (2026-12-21) |
| Upstream licence | MIT-0 |
| Run date | 2026-12-21 |
| Sample input | The puppet purchasing assistant: `fixtures/puppet/purchase.feature`, `fixtures/puppet/skills/purchase-request/SKILL.md`, `fixtures/puppet/worlds/*.json`, `puppets/common/puppet_tools.py` |

No upstream file is copied here. The artifacts were written by following the upstream stage
rules at the commit above; the text is ours.

## What was run

- Requirements Analysis: `core/aidlc-common/stages/inception/requirements-analysis.md`
- User Stories: `core/aidlc-common/stages/inception/user-stories.md`

## Deviations from an engine-recorded run

The `aidlc` runtime and harness were not installed, so everything that lives in the engine
was not executed:

- no engine state, no orchestration, no approval gates: the answers the stages would ask
  the person were decided by the implementer from the puppet contract;
- no sensors (required sections, upstream coverage, traceability);
- no mob dispatch of the support agents (design, developer, quality) and no reviewer round;
- `personas.md`, the user-stories assessment and `traceability.json` were not produced; the
  personas are summarized in `stories.md`, which ends with the FR/NFR coverage table.

The output is a faithful reading of the published stage instructions, not an
engine-recorded AI-DLC run. It matters most for the precision of the acceptance criteria:
a real run would have had the quality agent review their testability.
