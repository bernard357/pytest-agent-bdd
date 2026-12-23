# Steering methodologies

This page compares how three steering methodologies give a team first-hand control of behavioural tests, or leave them to the agents that write the code: **Spec Kit** (the baseline), **AWS AI-DLC** and the **BMAD Method**. It is the shared deliverable of [#48](https://github.com/bernard357/pytest-agent-bdd/issues/48) (AI-DLC) and [#49](https://github.com/bernard357/pytest-agent-bdd/issues/49) (BMAD); Spec Kit is already covered by the Agent BDD extension ([#35](https://github.com/bernard357/pytest-agent-bdd/issues/35), [#46](https://github.com/bernard357/pytest-agent-bdd/issues/46), [#47](https://github.com/bernard357/pytest-agent-bdd/issues/47)).

The question is not which tool writes nicer documents. It is: **where does expected behaviour live, who writes the tests that gate the build, and is there a human gate on them before the code exists?** A methodology that answers "an agent writes the tests from the code an agent wrote" leaves the team with no independent check, however good its planning is.

Each assessment runs the same six-question grid on a pinned commit and keeps its evidence in `fixtures/`: `fixtures/spec-kit/` for Spec Kit, `fixtures/aidlc/` for AI-DLC (commit `1b0c78a`) and `fixtures/bmad/` for BMAD (commit `466d3822`).

## The grid

| # | Question | Spec Kit | AI-DLC | BMAD |
| --- | --- | --- | --- | --- |
| 1 | Where does expected behaviour live, in which format, with which ids? | `spec.md`: Given/When/Then acceptance scenarios, `FR-xxx` requirements | `requirements.md` (`FR`/`NFR` ids), then `stories.md` (`US`/`AC` ids), in Markdown; the traceability sensor keeps the ids stable across stages | The ticket tree: EARS requirements in initiative, epic and story files, with `CAP-N`, `E0X-REQ-xx` / `REQ-NN`, `INV-N` and `OKR-N` ids; `tickets.toml` orders the work; older stories keep Given/When/Then |
| 2 | Who writes the tests that gate the build? | The agent, during `/speckit.implement`, from the spec and the code | Agents: Code Generation writes the test files and unit-test instructions, Build and Test extends and runs them; a person approves the plan and the results | Agents: `bmad-build` writes unit tests with the code, `bmad-qa-generate-e2e-tests` and TEA's `bmad-tea-automate` generate API and end-to-end tests from existing code; TEA's red mode can write failing acceptance tests first (ATDD), when customized in |
| 3 | Is there a human gate on the tests before implementation? | On documents (checklists, analyze), not on tests | On the plan: Plan Approval covers the test files and unit-test instructions; not on each test, and the Testing Contract can be edited after approval without human approval | On the story and the build plan: a person approves the refined story (`refined: true`) and the plan, then marks the story done after the build; tests are not gated before implementation |
| 4 | Can the method express the behaviour of an agent (tools called, order, budgets), or only of an application? | Application only; Agent BDD adds agent assertions (tool calls, order, budgets, judges) | No: the artifacts and test types are those of an application; tool calls, order, budgets and model non-determinism have no vocabulary | Only as free prose: an EARS requirement can state a tool order or a budget, but the built-in test generation targets an application's API or UI and has no agent-specific assertions |
| 5 | Are tests traced back to requirement ids and run as a CI gate? | Not by Spec Kit; Agent BDD adds `@FR-xxx` tags and a coverage check that can run in CI | Yes, stronger than Spec Kit: element-level traceability from `FR`/`NFR` to `US`/`AC` to units and code, a deterministic sensor, a cross-unit coverage gate and a CI Pipeline stage | Traced: ids are copied onto scenarios derived from a ticket, and `tickets.py trace` checks coverage (TEA adds a trace audit). No CI gate in the method: builds commit locally and never push without permission |
| 6 | Where could a drafting step hook in, and through which extension mechanism? | The `after_plan` hook of a community extension | A plugin contribution (overlay) on User Stories or Build and Test, optionally with a sensor, or a new stage; plugins add stages, agents, scopes, sensors and additive stage fragments | A module or skill: BMAD is modular (`bmod` format, installed with the Skills CLI), `bmad-customize` customizes skills, Toolsmith builds modules, and TEA is the existing test module. A drafting step could be a skill invoked after the stories are refined and before `bmad-build` |

## Spec Kit: intent first, tests by the agent

Spec Kit turns intent into `spec.md`, `plan.md` and `tasks.md`, then an agent implements the tasks. Its gates - checklists, `/speckit.analyze` - check the documents, not the behaviour: nothing executes the acceptance scenarios before the code is written. The tests come from the same agent that writes the code, from the same spec, which is the common-cause failure this project exists for.

The Agent BDD extension adds the missing layer without changing Spec Kit's loop: `gherkin-from-spec-kit` drafts scenarios about the agent from `spec.md` with `@FR-xxx` tags, `gherkin-scaffold-steps` binds them, and `pytest_agent_bdd.spec_coverage` checks that a scenario or a unit test cites every requirement, and that every citation points at a requirement. The [Spec Kit guide](spec-kit-guide.md) covers the workflow and compares it with `spec-kit-bdd`.

## AI-DLC: traceability first, tests by the agents

AI-DLC (AWS's AI-Driven Development Lifecycle, `awslabs/aidlc-workflows`) runs Inception - requirements, stories, design - then Construction - code, tests, CI - with a human plan approval between them. It is the strongest of the three on traceability: `FR`/`NFR` ids are permanent keys, every stage writes a traceability table, and a deterministic sensor fails on a gap or an orphan; at Build and Test a cross-unit gate prints every requirement or acceptance criterion that no test covers.

Its weakness is the same one, one level down: the agents write the tests. Code Generation writes the test files and the unit-test instructions, Build and Test generates the rest by strategy and runs them, and the human gate sits on the plan, not on the tests - the Testing Contract can be edited after approval, and those edits are explicitly not human-approved. The method also models an application, not an agent: tool order, budgets and non-determinism have no vocabulary. The emulated Inception sample in `fixtures/aidlc/` holds 8 stories and 14 acceptance criteria; all 14 mapped to a scenario, but 3 needed a `# TODO` because the criterion leaves a value undecided. Verdict from [#48](https://github.com/bernard357/pytest-agent-bdd/issues/48): AI-DLC gives first-hand control of requirements and traceability, not of behavioural tests.

## BMAD: the ticket is the spec, and the person owns acceptance

BMAD is the most popular of the three by GitHub stars (over 56,000 in December 2026). It plans through named agents - analyst, product manager, architect, product owner - and keeps the result in a ticket tree under `_bmad-output/`: an initiative holding epics, each epic holding stories, each story a refined verification contract. Requirements are flat atomic EARS clauses (`E0X-REQ-xx` or `REQ-NN`), invariants are binary rules (`INV-N`), and `tickets.py trace` checks that every declared id is covered by a story and that no story cites a dangling id.

What BMAD gets right is the human ownership of the contract: the product owner writes the story with the person, the person approves it, and a build **never marks its own story done** - it stops at `built` and acceptance stays with the human. The weakness is the same one as Spec Kit's, one level down: the test suites are generated by agents from the code after implementation. `bmad-qa-generate-e2e-tests` "generates tests directly from existing code", and TEA's Automate does the same with more structure. ATDD (a failing acceptance test before the build) exists, but only as an opt-in mode reached through customization.

### The run behind this column

One BMAD 7.2.1 planning run on the puppet purchasing assistant (`fixtures/puppet/`) is recorded in `fixtures/bmad/`, at BMAD-METHOD commit `466d3822` (2026-12-12). The run wrote an initiative, sliced two epics, refined the first epic into six EARS requirements and planned it into two refined stories; `tickets.py trace` reports the epic clean and `spec_lint.py` reports no findings. The first story is kept verbatim in `fixtures/bmad/`.

From that story, a person drafted four Gherkin scenarios with `@E01-REQ-xx` and `@INV-x` tags: the tool sequence, the order's quantity argument, the purchase order reference and the run limits. Every step it uses already exists - the pytest-agent-bdd built-in steps plus the puppet-domain step `Given the puppet world "<name>"` - so no new step was needed. The `bmad-qa-generate-e2e-tests` workflow was then followed on the same puppet: it proposed ten scenarios covering every world, including refusals, the supplier retry, the injected instruction, a malformed request and the 500 EUR boundary. Both files run green against the LangGraph puppet - fourteen new scenarios, no new step - which is the replayable proof that the drafted contract is executable, not just readable.

The comparison of the two sets is the evidence:

- **Only the hand-drafted contract** asserts the call sequence from `load_skill`, the `quantity` argument, the one-order cap and the six-call cap. These are the constraints the story states and a code-derived test tends to skip, because the visible outcome is right even when they are violated.
- **Only the generated scenarios** reach the refusal worlds, the retry, the injection and the boundary amount. A generated suite is broad and shallow: it enumerates the code's branches.
- **Both** assert the purchase order reference and the absence of a tool error on the happy path.

A curated contract is narrow and deep, a generated suite is broad and shallow, and the ticket's EARS requirements are what let either one be traced. The drafting skills that already exist for Spec Kit show the shape of a BMAD route: story to `Feature:`, `REQ`/`INV`/`OKR` ids to tags, drafted file reviewed by a person.

## What the three give, and what they leave

The pattern holds across all three. Each methodology gives the team real control of the *requirements*: a spec, a ticket tree or a traceability chain that a person reviews. None gives first-hand control of the *tests*: in each, the agents write them from the same source the agents write the code from, and the human gate sits on a document or a plan. BMAD goes one step further on acceptance - a build cannot close its own story - and AI-DLC goes one step further on traceability, but neither puts a human-owned executable contract between the requirement and the code.

That is the gap a curated Gherkin contract fills, and for an agent under test it is the decisive one: a tool called in the wrong order or a skipped refusal is invisible in the final answer, so a generated test that only checks the answer cannot catch it. The three assessments agree on the recommendation: keep the manual route documented here (story or spec to `Feature:`, ids to tags, a person drafts and owns the scenarios), and build a module or plugin only when a user asks. The capability hold of the project still applies.

## Next steps

- Read [From a Spec Kit spec](spec-kit-guide.md) for the baseline workflow, or [the puppet workbook](puppet-workbook.md) for the agent these examples run.
- Replay the material from `fixtures/spec-kit/`, `fixtures/aidlc/` and `fixtures/bmad/`; each README records its commit and licence.
