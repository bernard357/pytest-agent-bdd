# Contributor recruitment plan

Make the project easy to contribute to before trying to attract an audience. Aim for three to
five active contributors for the first release, not twenty occasional ones.

## Who we need

| Profile | Could own | Priority |
|---|---|---|
| pytest / Python developer | Core fixtures, pytest integration, packaging | Very high |
| LangGraph developer | First framework adapter | Very high |
| Agent-framework developer | Additional integrations | High |
| LLM evaluation specialist | Judge validation and metrics | High |
| Technical writer | Quick start, tutorials, API docs | High |
| CI/CD developer | GitHub Actions, compatibility matrix | Medium |

Most valuable: someone who maintains a real agent application and can test the plugin on it.

## Repository readiness

- [x] README with a working example
- [x] CONTRIBUTING.md
- [x] Roadmap with scoped milestones
- [x] Automated tests and lint in CI
- [x] Documented adapter interface
- [ ] Issue labels: `good first issue`, `help wanted`, `integration`, `documentation`
- [ ] Well-scoped issues (objective, scope, acceptance criteria, effort) — see template below

### Issue template: framework adapter

> **Title:** Implement a CrewAI adapter
> **Objective:** Translate CrewAI execution into `AgentExecution`.
> **Scope:** `CrewAIAdapter`; capture output; normalize tool calls where available; report
> framework errors via `status`/`error`; unit tests with a mocked or deterministic execution.
> **Acceptance criteria:** passes the shared adapter contract tests; no mandatory CrewAI
> dependency in core; runnable example; documented trace-extraction limitations; the pull
> request adds the `crewai` extra to `pyproject.toml` and the `BUILTIN_INTEGRATIONS` entry.
> **Effort:** 1–3 days.

## Channels

| Channel | Audience | Approach |
|---|---|---|
| GitHub | pytest and agent-framework contributors | Integration discussions, targeted issues |
| Discord | LangGraph, CrewAI, agent-dev communities | Find people interested in testing and integrations |
| Reddit | Python, LangChain, LocalLLaMA, AI engineering | Working demo, ask for feedback |
| Hacker News | OSS Python and AI developers | Launch with a technical demo |
| LinkedIn | Python engineers, AI platform teams | Explain the engineering problem, invite beta testers |
| PyCon / local meetups | Maintainers and practitioners | Demo the pytest workflow |

Respect self-promotion rules: take part in discussions first, ask moderators when required.

## Funnel

Discover → Try (no API key) → Engage (issue, idea) → Contribute (scoped PR) → **Own** (an
integration, a docs area, a subsystem). One maintainer per integration.

## Content

1. *Why testing AI agents requires more than checking their final answers.*
2. *Writing Gherkin acceptance tests for AI agents with pytest.*
3. *How to validate an LLM-as-a-judge before trusting its verdicts.*

## First 30 days

| Days | Action | Outcome |
|---|---|---|
| 1–5 | README, roadmap, CONTRIBUTING, issues | Repository ready |
| 6–10 | First technical demonstration | Initial visibility |
| 11–15 | Contact 10–15 relevant developers individually | Technical feedback |
| 16–20 | Small beta with early adopters | Real-world issues |
| 21–25 | Invite users to implement adapters | First external PRs |
| 26–30 | Publish progress, credit contributors | Retention |

Targets: 10–15 contacted, 5–10 beta testers, 2–3 external contributors, 3–5 external PRs,
1–2 integration contributors, at least 1 repeat contributor.

## Outreach message (draft)

> I'm building an open-source Python project called pytest-agent-bdd. It brings BDD-style
> acceptance testing to AI agents using Gherkin and pytest: test agent behavior — not just
> final answers — including tool calls, execution traces, state changes and evaluation
> criteria.
>
> I'm looking for a few early contributors interested in building framework integrations,
> improving the fixture and Gherkin APIs, developing custom judges and judge validation, or
> testing the plugin against real agent applications. The project is framework-independent,
> with a lightweight adapter API.
>
> Feedback is very welcome, especially if you already work with pytest or agent frameworks.
> [GitHub repository link]
