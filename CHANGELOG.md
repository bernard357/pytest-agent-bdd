# Changelog

## 0.1.0.dev0 — unreleased

- Project created from the design conversation of 26 November 2026
  (docs/conversation/2026-11-26-gherkin-evaluation-contracts.md).
- Normalized `AgentExecution` / `ToolCall` model and `AgentAdapter` protocol.
- `CallableAdapter` and `ToolRecorder` for custom Python agents.
- pytest plugin: core fixtures, `agent_integration` and `judge_datasets_dir` ini options,
  `agent_bdd` and `judge_validation` markers.
- Built-in Gherkin steps for outputs, tool calls, ordering, judges and judge validation.
- Lazy integration loading, optional-dependency detection, entry-point discovery;
  LangGraph adapter skeleton.
- Judge protocol, registry and contract checks.
- Judge validation: JSONL datasets, binary metrics, Cohen's kappa, per-category results,
  class-imbalance warnings, prompt-injection and repeatability tests.
- Customer-support example runnable without an API key.
