# pytest-agent-bdd workbook

__What you need to know.__ A scenario is a short test written in Gherkin, made of steps that start with Given, When or Then. An adapter connects your agent framework to those steps, and a judge scores an answer that a keyword cannot check. See the [Gherkin workbook](gherkin-workbook.md) for the format and [Getting started](getting-started-guide.md) for a first test.

## The problem

LLM-based agents are probabilistic, context-dependent and often non-deterministic. They
interpret requests, make decisions, invoke tools, interact with external systems, keep state
and adapt to intermediate results. Testing based only on deterministic inputs and expected
outputs cannot validate them comprehensively.

LLM evaluation frameworks measure response quality; observability platforms show execution
traces. Engineering teams still lack a lightweight, standard, developer-friendly way to:

- express expected agent behavior as readable, executable specifications;
- validate intermediate decisions, tool invocations and execution trajectories, not only
  final responses;
- verify business rules, operational constraints and safety invariants;
- combine deterministic assertions with semantic evaluations by LLM judges;
- run agent acceptance tests in existing automated test suites and CI/CD pipelines;
- detect behavioral regressions when models, prompts, configurations or frameworks change.

Teams fall back on ad hoc scripts, hand-curated cases and disconnected tools — costly to
maintain, hard to reproduce, and weak evidence before deployment.

## The approach

A pytest plugin, built on pytest-bdd, that brings Behavior-Driven Development to agent
acceptance testing: Gherkin scenarios are the behavioral contract, pytest runs them, and a
small adapter keeps the plugin independent of any agent framework.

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

> These references were listed by ChatGPT during the design conversation and have **not been
> verified**. Check titles, authors, dates and DOIs before citing them anywhere public.

### BDD, Gherkin and AI agents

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
