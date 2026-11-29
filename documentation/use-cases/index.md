# Use cases

Each page starts from a question you may have about your own agent, and shows a scenario that answers it. The Gherkin comes from the example files of the repository, so the scenarios you read are the ones the test suite runs.

| Use case | Page | Example or test file | Key steps | Frameworks |
|---|---|---|---|---|
| Check the tool calls of a support agent | [Tool-using agent](tool-using-agent.md) | `examples/customer-support/features/refund.feature` | `should be invoked before`, `should be called with`, `should not invoke` | Any agent, shown with a Python function |
| Check a behavior that is not always the same | [Non-deterministic agents](non-deterministic-agents.md) | `examples/customer-support/features/refund.feature` | `5 times`, `at least 4 of the runs`, `at least 80% of the runs` | Any agent |
| Stop loops, overspending and unsafe calls | [Budget and safety](budget-and-safety.md) | `examples/customer-support/features/refund.feature` | `at most 4 tool calls`, `at most 4000 tokens`, `should not be called with` | Any agent that reports usage |
| Run on every pull request without a model | [Offline CI](offline-ci.md) | `examples/customer-support/cassettes/` | `--agent-record`, `--agent-replay`, `--agent-replay-runs` | Any agent |
| Know how wrong your judge is | [Trusting a judge](trusting-a-judge.md) | `examples/customer-support/features/judge_validation.feature` | `the judge accuracy should be at least`, `should be robust to` | Any judge |
| Check a graph through its nodes | [LangGraph agent](langgraph-agent.md) | `examples/langgraph/features/langgraph_agent.feature` | `no tool call should report an error`, `should be invoked before` | LangGraph |
| Check what a coding agent does in a folder | [Coding agent (Pi)](coding-agent-pi.md) | `examples/pi/features/pi_agent.feature` | `should be called with "path"`, `no tool call should report an error` | Pi |
| Use the OpenAI Agents SDK | [OpenAI Agents SDK](openai-agents.md) | `tests/test_openai_agents.py` | `agent_under_test` fixture | OpenAI Agents SDK |
| Use Strands Agents | [Strands Agents](strands.md) | `tests/test_strands.py` | `agent_under_test` fixture | Strands Agents |
| Use Pydantic AI | [Pydantic AI](pydantic-ai.md) | `tests/test_pydantic_ai.py` | `agent_under_test` fixture | Pydantic AI |

The three pages for the OpenAI Agents SDK, Strands and Pydantic AI have no example folder yet. They import the tools from the adapter tests and copy one scenario, which I ran with the setup shown.

If you have no agent yet, start with [Getting started](../getting-started.md).
