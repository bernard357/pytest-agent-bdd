# pytest-agent-bdd workbook

__What you need to know.__ A scenario is a short test written in Gherkin, made of steps that start with Given, When or Then. An adapter connects your agent framework to those steps, and a judge scores an answer that a keyword cannot check. See the [Gherkin workbook](gherkin-workbook.md) for the format and [Getting started](getting-started-guide.md) for a first test.

## The problem: a spec constrains generation, it does not verify it

LLM-based agents are probabilistic, context-dependent and often non-deterministic. They
interpret requests, make decisions, invoke tools, interact with external systems, keep state
and adapt to intermediate results. The same request can produce another sequence of tool
calls, other arguments, another answer, with no change to the code or the prompt.

Spec-driven development addresses what an agent produces: a specification narrows the space
of likely generations, and that is its job. It is not a check on the output. Generated tests
inherit the same weakness. When the coding agent writes the tests from the same specification
as the code, a gap in the specification passes through both: if the spec is ambiguous about a
refund that needs confirmation, the code and the tests agree on the same wrong reading, and
CI stays green. This is a common-cause failure, two parts that should protect each other
sharing one cause of failure, and the release gate is no longer under human control. Asking a
person to review the zillions of generated tests does not scale either.

LLM evaluation frameworks measure response quality; observability platforms show execution
traces. What is missing is not more tests, but a small contract that a person holds, outside
the loop that generates the code.

## What an efficient behavioral gate requires

The [Specs constrain generation](https://boringsteps.org/specs-constrain-generation) post
states three requirements, and this plugin is built around them.

1. __Behavioral control in pre-production, enforced by CI.__ The gate runs in the pipeline
   and blocks the merge when behavior is not what was agreed. It is not runtime policy:
   gateways, guardrails and permission boundaries enforce rules on every action in
   production, while a test samples behavior before release and gives evidence, not a
   guarantee. You need both. Because behavior varies between generations, the gate may run
   a scenario several times and assert a pass rate.

2. __A narrow contract, owned and curated by humans.__ The critical journeys, the refusals,
   the safety rules and the budgets: short enough to be read and reviewed for real. A
   contract of 500 generated scenarios is another pile of tests nobody reads. The coding
   agent must not be able to change it: protect it in your git back-end, and tell your agents
   in AGENTS.md or similar.

3. __Independence of the agent harness.__ The contract lives outside the agent, does not
   interfere with it, and still runs when you change harness or methodology. It observes the
   agent from outside, through tool calls, their order and arguments, answers and costs. It
   does not depend on how the code was produced.

## The approach: Gherkin, pytest and one adapter

Gherkin describes behavior as examples in plain text. Each scenario states a context
(`Given`), a trigger (`When`) and what must be true (`Then`), and says nothing about prompts,
models, frameworks or classes. It is readable without the code of the agent or the spec it
was built from, and executable by a test runner, so the same contract applies to any agent
that can be observed from outside.

pytest-agent-bdd is a pytest plugin, built on pytest-bdd, that brings this contract to agent
acceptance testing: Gherkin scenarios are the contract, pytest runs them, and a small adapter
keeps the plugin independent of any agent framework.

| Requirement | How the plugin delivers it |
|---|---|
| Enforced by CI | Ordinary pytest tests in the pipeline you already have; markers select the cheap and the expensive scenarios; recorded runs replay offline; pass-rate steps handle non-deterministic behavior |
| Narrow and human-owned | Feature files that fit in a pull request; tags; domain steps; drafts from a spec that stay drafts until a person curates them |
| Independent of the harness | A framework-free core and one adapter boundary: any Python callable, or LangGraph, the OpenAI Agents SDK, Strands Agents, Pydantic AI and Pi |

Once the contract is in place, it can validate several dimensions of a run:

| Testing dimension | What is validated |
|---|---|
| Functional behavior | The agent achieves its objective |
| Interaction behavior | The right tools are invoked with valid arguments |
| Execution behavior | Workflows and sequencing constraints are followed |
| State management | State is maintained and updated correctly |
| Business rules | Operational constraints and policies are respected |
| Safety | Prohibited actions and side effects are prevented |
| Semantic quality | Relevance, factuality, groundedness (via judges) |

Judges are themselves validated against independent, human-labelled datasets.

## Example

An output-only test accepts "Your refund has been processed successfully." even if the agent
skipped the order lookup, skipped the eligibility check, refunded without authorization,
called the wrong tool, or never processed anything. A behavioral contract checks the process:

```gherkin
Scenario: Process an authorized refund
  Given the agent input field "confirmed" is "yes"
  When I ask "Please refund order ORD-123"
  Then the agent should invoke the "process_refund" tool
  And the "process_refund" tool should be called with "amount" equal to "100"
  And the "check_refund_eligibility" tool should be invoked before the "process_refund" tool
```

## Principles

- **Declarative** — behavior written as readable Gherkin.
- **Executable** — specifications run as ordinary pytest tests.
- **Observable** — tool interactions and intermediate state are assertable.
- **Extensible** — any agent framework, model provider or evaluation strategy.
- **Integrable** — reuses the Python testing ecosystem and CI/CD.

## What it is not

__LLM benchmarking__

- Its purpose: Compare models on datasets
- pytest-agent-bdd: Test application-specific behavior

__LLM evaluation__

- Its purpose: Measure output quality
- pytest-agent-bdd: Define executable acceptance criteria

__Observability__

- Its purpose: Understand what happened
- pytest-agent-bdd: Decide whether behavior was acceptable

__Agent simulation__

- Its purpose: Generate interactions
- pytest-agent-bdd: Validate expected behavior

__Unit testing__

- Its purpose: Test isolated components
- pytest-agent-bdd: Test complete agent workflows

These complement the plugin rather than compete with it.

> How can we establish that an AI agent behaves correctly, not just that it produces a
> plausible answer?
## Next steps

### The case for behavioral contracts

- [Specs constrain generation](https://boringsteps.org/specs-constrain-generation) is the
  argument behind this project: a specification constrains what an agent generates, while a
  behavioral contract, owned by humans and independent of the harness, verifies the agent it
  produced. The [Gherkin workbook](gherkin-workbook.md) covers why Gherkin is the practical
  format today.

### BDD, Gherkin and AI agents

> The references below were listed by ChatGPT during the design conversation and have **not
> been verified**. Check titles, authors, dates and DOIs before citing them anywhere public.

- Bhagat, P. et al. (2025). *Evaluating Compound AI Systems through Behaviors, Not
  Benchmarks.* Findings of EMNLP 2025. — Strongest conceptual basis: behavior-driven
  evaluation of agents with tools and retrievers, using Given/When/Then specifications.
- Dai, W. et al. (2026). *ABTest: Behavior-Driven Testing for AI Coding Agents.* arXiv,
  April 2026. — Behavioral patterns from real failure reports turned into executable tests;
  647 cases, three agent families.
- Mertka, M., Śmiałek, M. (2026). *Evaluating the Effectiveness of LLM Agents Generating API
  Implementations from Gherkin Scenarios: A Pilot Study.* ENASE 2026, pp. 707–718.
  DOI 10.5220/0014726900004015.
- Qi, B. et al. (2026). *Benchmarking LLM Agents for Behaviorally Adequate Test Generation
  from Software Requirements* (Req2Test-Bench). — 82.8% passing generated tests but only
  33.8% behavioral adequacy: a passing scenario is not proof of adequate validation.
- Hassani, Sabetzadeh, Amyot (2026). *From Law to Gherkin: A Human-Centred Quasi-Experiment on
  the Quality of LLM-Generated Behavioural Specifications from Food-Safety Regulations.*

### Agent benchmarks (what contracts should cover)

- τ-bench (2024) — tool-using agents, multi-turn tasks, policy compliance.
- AgentBench (2023) — agents across interactive environments.
- SWE-bench (2024) — agents solving real software issues.
- TRAJECT-Bench (2025) — tool selection, argument correctness, execution order.

### LLM-as-a-judge

- OpenAI — *Evaluation best practices* (rubrics, grader vs human agreement, position and
  verbosity bias).
- *Judging the Judges* (ACL 2025).

### Adjacent tools

Cucumber · pytest-bdd · DeepEval · promptfoo · Ragas · Inspect AI · LangSmith · OpenTelemetry
