# Group the digest by framework (#42)

State: OPEN

The digest groups results by framework — pydantic-ai, langgraph, strands, openai-agents
and pi — and names the failing scenario inside each group. This work is already on `main`;
the issue was left open by mistake. Draft it as intent that shipped, not as unfinished work.

## Release checklist

The nightly workflow lives in `.github/workflows/nightly.yml`, and the digest job is the
last step of that workflow. Tests of the workflow itself run in `tests/test_workflow.py`.
