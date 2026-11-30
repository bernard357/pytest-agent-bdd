# Roadmap, sizing and adoption plan

## Milestones

Acceptance testing first; judge validation is the second adoption wave. Releases are CalVer tags (`vYYMMDD`) and carry no scope: each one ships the milestones that are done. The API-stability promise is carried by the "Development Status" classifier in `pyproject.toml`.

| Milestone | Scope | Status |
|---|---|---|
| Acceptance testing | Gherkin acceptance testing, fixtures, custom adapters | Done |
| Framework integrations | LangGraph, OpenAI Agents SDK, Strands Agents, Pydantic AI and Pi adapters, traces, tool assertions | Done |
| Judges and validation | Custom judges and basic judge validation | Done (binary metrics, injection, repeatability, paraphrase, verbosity and position bias) |
| Stable API | Stable API, polished documentation, CI support | Open |

## MVP checklist

- [x] `AgentAdapter` protocol and normalized `AgentExecution`
- [x] `CallableAdapter` for custom Python agents (no framework, no API key)
- [x] Core fixtures: `agent`, `agent_input`, `agent_execution`, `agent_result`, `agent_trace`,
      `tool_calls`, `agent_state`
- [x] Assertion helpers with diagnostic failure messages
- [x] Built-in Gherkin steps for outputs, tool calls and ordering
- [x] Optional-dependency detection, lazy loading, entry-point discovery
- [x] `judges` registry and judge contract checks
- [x] Human-labelled JSONL datasets, binary metrics, validation report
- [x] Prompt-injection and repeatability robustness tests
- [x] End-to-end customer-support example (deterministic)
- [x] LangGraph adapter: node-level trace via streaming, tested in CI with the extra
- [x] Shared adapter contract test suite (for contributors' adapters)
- [x] Paraphrase, position, verbosity bias tests
- [x] OpenAI Agents SDK adapter: run items to trace, tool calls paired by call id, usage
- [x] Strands Agents adapter: tool calls paired by `toolUseId` from the messages, usage, agent factory
- [x] Pydantic AI adapter: tool calls paired by `tool_call_id` from the run messages, usage, agent factory with deps
- [x] Pi adapter: runs `pi --mode json`, tool calls paired by `toolCallId` from the event stream, usage and cost
- [x] LLM-backed example: the puppet runs live on Amazon Bedrock for Pydantic AI and LangGraph, with recordings replayed in CI
- [x] Docs site: getting started, adapter guide, judge guide, judge validation guide
- [x] Terminal recording: scenario passes, agent changes, scenario fails with diagnostics
- [x] First CalVer release (`v261130`, published to PyPI as `261130`)

## Size estimate (V1)

Engineering estimates from the design conversation, not measurements.

| Item | Estimate |
|---|---|
| Production code | ~4,000 LOC (range 3,000–5,000) |
| Test code | ~3,000 LOC (range 2,400–3,950) |
| Documentation | 12,000–15,000 words (30–45 pages) |
| Effort | 7–10 weeks, one experienced full-time developer |

By stage: MVP 1,200–2,000 LOC · V1 3,000–5,000 · V2 (ecosystem) 6,000–10,000 cumulative.

Tests must cover the plugin itself, including: agent failure vs assertion failure, missing
optional dependency errors, custom adapter replacing a built-in one, malformed judgments,
an always-PASS judge not passing validation, class-imbalance reporting, prompt injection.

## Six-week adoption plan

| Week | Focus | Deliverables |
|---|---|---|
| 1 | Developer experience | Core API and fixtures, deterministic example agent, first steps, five-minute quick start validated |
| 2 | Useful acceptance tests | Tool-call and execution assertions, custom adapters, actionable failure reports, example repository |
| 3 | First integration | One framework integration, optional-dependency install tests, adapter guide |
| 4 | Judge support | Judge registration, normalized judgments, labelled datasets, basic metrics |
| 5 | Docs and beta | Installation and integration docs, CI examples, 5–10 external beta users |
| 6 | Public release | Beta fixes, first stable release, announcement, tutorial |

## Adoption metrics (internal targets)

| Metric | Target |
|---|---|
| Time to first passing test | < 10 minutes |
| Quick-start completion | > 80% of testers |
| External beta users | 5–10 |
| External agent adapters | 2–3 |
| Example scenarios | 5–10 |
| Installation success | > 95% |
| Critical issues open at release | 0 |

Also track where people get stuck: installation, fixture configuration, adapter
implementation, trace extraction, step discovery, judge configuration.

**Key adoption test:** can a developer take an existing Python agent and write a useful
acceptance test without changing the agent's architecture?

## Integrations

| Integration | Strategy |
|---|---|
| Custom Python agent | Built into core |
| LangGraph | First-party |
| OpenAI Agents SDK | First-party |
| Strands Agents (AWS) | First-party |
| Pydantic AI | First-party |
| Pi | First-party |
| CrewAI | Community or later |
| Others | Documented adapter protocol + entry points |
