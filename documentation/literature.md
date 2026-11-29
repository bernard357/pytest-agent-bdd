# Related literature and tools

> These references were listed by ChatGPT during the design conversation and have **not been
> verified**. Check titles, authors, dates and DOIs before citing them anywhere public.

## BDD, Gherkin and AI agents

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

## Agent benchmarks (what contracts should cover)

- τ-bench (2024) — tool-using agents, multi-turn tasks, policy compliance.
- AgentBench (2023) — agents across interactive environments.
- SWE-bench (2024) — agents solving real software issues.
- TRAJECT-Bench (2025) — tool selection, argument correctness, execution order.

## LLM-as-a-judge

- OpenAI — *Evaluation best practices* (rubrics, grader vs human agreement, position and
  verbosity bias).
- *Judging the Judges* (ACL 2025).

## Adjacent tools

Cucumber · pytest-bdd · DeepEval · promptfoo · Ragas · Inspect AI · LangSmith · OpenTelemetry
