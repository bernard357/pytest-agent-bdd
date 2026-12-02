---
sidebar_label: Overview
---
# Use cases

Each page starts from a question you may have about your own agent, and shows a scenario that answers it. The Gherkin comes from the example files of the repository, so the scenarios you read are the ones the test suite runs.

[Tool-using agent](test-tool-calls-guide.md)

- Question: Check the tool calls of a support agent
- Example or test file: `examples/customer-support/features/refund.feature`
- Key steps: `should be invoked before`, `should be called with`, `should not invoke`
- Frameworks: Any agent, shown with a Python function

[Non-deterministic agents](test-non-deterministic-agents-guide.md)

- Question: Check a behavior that is not always the same
- Example or test file: `examples/customer-support/features/refund.feature`
- Key steps: `5 times`, `at least 4 of the runs`, `at least 80% of the runs`
- Frameworks: Any agent

[Budget and safety](test-budget-and-safety-guide.md)

- Question: Stop loops, overspending and unsafe calls
- Example or test file: `examples/customer-support/features/refund.feature`
- Key steps: `at most 4 tool calls`, `at most 4000 tokens`, `should not be called with`
- Frameworks: Any agent that reports usage

[Offline CI](test-offline-ci-guide.md)

- Question: Run on every pull request without a model
- Example or test file: `examples/customer-support/cassettes/`
- Key steps: `--agent-record`, `--agent-replay`, `--agent-replay-runs`
- Frameworks: Any agent

[Trusting a judge](test-judge-trust-guide.md)

- Question: Know how wrong your judge is
- Example or test file: `examples/customer-support/features/judge_validation.feature`
- Key steps: `the judge accuracy should be at least`, `should be robust to`
- Frameworks: Any judge

[LangGraph agent](langgraph-workbook.md)

- Question: Check a graph through its nodes
- Example or test file: `examples/langgraph/features/langgraph_agent.feature`
- Key steps: `no tool call should report an error`, `should be invoked before`
- Frameworks: LangGraph

[Coding agent (Pi)](pi-workbook.md)

- Question: Check what a coding agent does in a folder
- Example or test file: `examples/pi/features/pi_agent.feature`
- Key steps: `should be called with "path"`, `no tool call should report an error`
- Frameworks: Pi

[OpenAI Agents SDK](openai-agents-workbook.md)

- Question: Use the OpenAI Agents SDK
- Example or test file: `tests/test_openai_agents.py`
- Key steps: `agent_under_test` fixture
- Frameworks: OpenAI Agents SDK

[Strands Agents](strands-workbook.md)

- Question: Use Strands Agents
- Example or test file: `tests/test_strands.py`
- Key steps: `agent_under_test` fixture
- Frameworks: Strands Agents

[Pydantic AI](pydantic-ai-workbook.md)

- Question: Use Pydantic AI
- Example or test file: `tests/test_pydantic_ai.py`
- Key steps: `agent_under_test` fixture
- Frameworks: Pydantic AI

The three pages for the OpenAI Agents SDK, Strands and Pydantic AI have no example folder yet. They import the tools from the adapter tests and copy one scenario, which I ran with the setup shown.

If you have no agent yet, start with [Getting started](getting-started-guide.md).
