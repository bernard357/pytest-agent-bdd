# AI-DLC assessment findings

For ticket #48: does AI-DLC give the team first-hand control of behavioural tests, or
does it leave them to the agents that write the code? Assessed on
[awslabs/aidlc-workflows](https://github.com/awslabs/aidlc-workflows) at commit
[`1b0c78a`](https://github.com/awslabs/aidlc-workflows/commit/1b0c78af6ea614f5972d8a4bb4ee3009613a57b7)
(2026-12-21), on the grid shared with the Spec Kit baseline and the BMAD assessment in
#49. This page is the AI-DLC section to merge into
`documentation/steering-methodologies-guide.md` when #49 closes.

## The six questions

| # | Question | AI-DLC answer |
| --- | --- | --- |
| 1 | Where does expected behaviour live, in which format, with which ids? | `requirements.md` (FR/NFR ids), then `stories.md` (US/AC ids), Markdown, ids kept stable across stages by the traceability sensor |
| 2 | Who writes the tests that gate the build? | The agents: Code Generation writes the test files and unit-test instructions, Build and Test extends and runs them; the person approves the plan and the results |
| 3 | Is there a human gate on the tests before implementation? | On the plan, yes (Plan Approval covers the test files and unit-test instructions); on the tests themselves, no, and the Testing Contract can be edited after approval |
| 4 | Can the method express the behaviour of an agent? | No: the artifacts and test types are those of an application; tool calls, order, budgets and model non-determinism have no vocabulary |
| 5 | Are tests traced back to requirement ids and run as a CI gate? | Yes, stronger than the Spec Kit baseline: element-level traceability from FR/NFR to US/AC to units and code, a cross-unit coverage gate, and a CI Pipeline stage |
| 6 | Where could a drafting step hook in, and through which extension mechanism? | A plugin contribution (overlay) on User Stories or Build and Test, optionally with a sensor, or a new stage; plugins add stages, agents, scopes, sensors and additive stage fragments |

### 1. Where expected behaviour lives

`requirements.md` holds the intent, functional requirements as `FR{n}` with `FR{n}.{m}`
sub-requirements, non-functional requirements as `NFR{n}`, constraints, assumptions, out of
scope and open questions. The ids are permanent traceability keys, recorded in
`traceability.json` with their kind and never renumbered downstream
([requirements-analysis.md, Step 10](https://github.com/awslabs/aidlc-workflows/blob/1b0c78af6ea614f5972d8a4bb4ee3009613a57b7/core/aidlc-common/stages/inception/requirements-analysis.md)).
`stories.md` then holds `US{group}.{seq}` stories with acceptance criteria
`AC{group}.{seq}.{n}`
([user-stories.md](https://github.com/awslabs/aidlc-workflows/blob/1b0c78af6ea614f5972d8a4bb4ee3009613a57b7/core/aidlc-common/stages/inception/user-stories.md)).
Format is Markdown; the AC format is not prescribed, so prose is allowed - the sample
confirms it. Design stages add their own artifacts and ids (for example UX decisions
`UX{x}.{y}.{n}`), all traced the same way.

### 2. Who writes the tests

The agents. In Code Generation, test files are mandatory in the plan, the agent writes them
and the per-unit `unit-test-instructions.md`, and the person approves the plan
([code-generation.md](https://github.com/awslabs/aidlc-workflows/blob/1b0c78af6ea614f5972d8a4bb4ee3009613a57b7/core/aidlc-common/stages/construction/code-generation.md)).
Build and Test then generates the additional test instructions by strategy - minimal,
standard, comprehensive: integration, performance, security, contract, E2E, accessibility -
and executes them
([build-and-test.md](https://github.com/awslabs/aidlc-workflows/blob/1b0c78af6ea614f5972d8a4bb4ee3009613a57b7/core/aidlc-common/stages/construction/build-and-test.md)).
A human approves the code-generation plan and the Build and Test completion, not
individual tests.

### 3. Human gate on the tests

There is a gate before implementation, on the plan, and it covers the tests: Plan Approval
shows the plan with its test files and unit-test instructions, and the person approves it
([code-generation.md, Step 3](https://github.com/awslabs/aidlc-workflows/blob/1b0c78af6ea614f5972d8a4bb4ee3009613a57b7/core/aidlc-common/stages/construction/code-generation.md)).
Two limits. The Testing Contract that orders the tests (TDD, ATDD, test-after) is rendered
from Testing Posture memory rules, and post-approval edits of the contract are explicitly
permitted by Code Generation's lowered-fence rule; Build and Test says not to describe
those edits as human-approved
([build-and-test.md, Step 1](https://github.com/awslabs/aidlc-workflows/blob/1b0c78af6ea614f5972d8a4bb4ee3009613a57b7/core/aidlc-common/stages/construction/build-and-test.md)).
And the Build and Test gate opens after the tests have run. So: a gate on the plan, not on
each test, and not on post-approval changes.

### 4. Agent behaviour

No. The method models an application: requirements, stories, design, units, code, and
software test types (unit, integration, performance, security, contract, E2E,
accessibility). It has no concept of tool calls, call order, budgets or the
non-determinism of a model, and its loop-back machinery handles failing code, not a flaky
agent. A team can write agent-behaviour checks as custom test instructions or a plugin,
but the methodology gives no vocabulary for them. The puppet sample shows the gap: the
behaviour that matters - tool order, no approval below the threshold, one retry, ignoring
an injected instruction, token budget, 4/5 reliability - has no home in `requirements.md`
except as prose FRs and NFRs.

### 5. Traceability and CI

Yes. Each stage writes a traceability table mapping upstream FR/NFR ids to its targets, and
the deterministic traceability sensor fails on GAP, ORPHAN, missing rows or invalid targets
([aidlc-traceability.md](https://github.com/awslabs/aidlc-workflows/blob/1b0c78af6ea614f5972d8a4bb4ee3009613a57b7/core/sensors/aidlc-traceability.md)).
At Build and Test, a cross-unit final coverage gate prints every requirement, acceptance
criterion and UX decision that no test covers, and uncovered ids must be surfaced at the
approval gate
([build-and-test.md, Step 10](https://github.com/awslabs/aidlc-workflows/blob/1b0c78af6ea614f5972d8a4bb4ee3009613a57b7/core/aidlc-common/stages/construction/build-and-test.md)).
CI is its own construction stage, and the Testing Contract carries "Run the selected tests
in CI before merge." when the plan runs it
([ci-pipeline.md](https://github.com/awslabs/aidlc-workflows/blob/1b0c78af6ea614f5972d8a4bb4ee3009613a57b7/core/aidlc-common/stages/construction/ci-pipeline.md)).
This goes further than Spec Kit, which has no requirement-to-test trace at all; Agent BDD
adds `@FR-xxx` tags and a coverage check on top of it.

### 6. Extension mechanism

Through the plugin seam. A plugin is a harness-neutral tree with a manifest that
`contributes` stages, overlays (additive contributions to core stages), agents, scopes,
knowledge, sensors, tools and memory
([18-plugin-mechanism.md](https://github.com/awslabs/aidlc-workflows/blob/1b0c78af6ea614f5972d8a4bb4ee3009613a57b7/docs/reference/18-plugin-mechanism.md)).
Contributions are anchored fragments: `test-pro` contributes fragments to Build and Test
after steps 8 and 9, two sensors (coverage threshold, requirement coverage), and a stage
([plugin.json](https://github.com/awslabs/aidlc-workflows/blob/1b0c78af6ea614f5972d8a4bb4ee3009613a57b7/plugins/test-pro/.aidlc-plugin/plugin.json),
[build-and-test contribution](https://github.com/awslabs/aidlc-workflows/blob/1b0c78af6ea614f5972d8a4bb4ee3009613a57b7/plugins/test-pro/contributions/construction/build-and-test.md)).
A Gherkin drafting step could be an overlay on User Stories (after generation, drafting
features from the ACs) or on Build and Test (before the test instructions), optionally with
a sensor that checks AC tag coverage. The alternative is a new stage in Construction.

## What the sample showed

The emulated Inception run is in `inception/` (see `README.md` for its deviations): 8
stories, 14 acceptance criteria, and `purchase-request.feature` drafted by hand.

- The ids work. `US` to `Feature`, `AC` to tags maps cleanly, and the FR/NFR to US/AC
  trace is what makes the sample usable.
- The AC prose is not testable by itself. All 14 criteria found a scenario, but 3 needed a
  `# TODO` because the criterion leaves a value undecided: AC1.1.1 (the order reference
  format), AC1.8.2 (the token budget), AC1.8.3 (the reliability threshold). The other 11
  only became executable by taking the exact words and numbers from the skill rules or the
  scripted worlds - not from the criteria.
- The criteria describe an application. The behaviours that matter for an agent (call
  order, retry, injected instruction, budgets) had to be added as FRs/NFRs by hand, and no
  AI-DLC test type covers them.
- The puppet's step vocabulary already covers most of the draft: 14 of the 15 distinct
  steps used are built into pytest-agent-bdd or shared by the puppets; the missing one is
  the world binding, plus a conftest and tag registration (listed at the bottom of the
  feature file).

## Verdict

AI-DLC does not give the team first-hand control of behavioural tests. It gives strong
first-hand control of requirements and of their traceability: FR/NFR ids are permanent
keys, every stage traces upstream ids, and a deterministic sensor refuses gaps, so tests
are accountable to requirements in a way the Spec Kit baseline cannot show. But the tests
are written by the agents from the same plan the agents wrote, and the only human gate sits
on that plan - with post-approval edits of the Testing Contract explicitly allowed and
explicitly not human-approved. And the method has no vocabulary for agent behaviour: tool
order, budgets and non-determinism enter only as prose or as custom tests in a plugin. A
curated Gherkin contract adds exactly what is missing: an executable, human-owned statement
of what the agent does, independent of the agent that wrote the code, which AI-DLC's
traceability can carry as one more artifact.

## Recommendation

**Documented manual route now, plugin when a user asks.** The plugin seam is real and a
Gherkin drafting overlay would fit on User Stories or Build and Test, but no user has asked
for an AI-DLC plugin and the capability hold of the project applies. The manual route is
viable today because the US/AC ids are stable: draft the feature by hand from `stories.md`,
as this sample does, and check it with pytest-agent-bdd. Reassess after #49, when the three
assessments are compared in the guide.

## Handoff notes for #49

- The Spec Kit baseline row is in the #48 ticket body; the AI-DLC row is above; BMAD's row
  is #49's.
- The comparison page `documentation/steering-methodologies-guide.md` is written when #49
  closes; this section is ready to merge as is.
- The sample is reusable: `fixtures/aidlc/` holds the requirements, stories and drafted
  feature, with the upstream commit pinned in `README.md`.
