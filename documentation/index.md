---
description: Behavioral acceptance testing for AI agents with Gherkin and pytest. Test outputs, tool calls, execution traces and custom judges.
---

# pytest-agent-bdd

__Test your AI agents like you test your software.__

Write behavioral acceptance tests for AI agents using Gherkin and pytest. Assert on outputs, tool calls, execution order and custom evaluation criteria, and validate the judges you rely on.

![A scenario passes, the agent changes, the same scenario fails with diagnostics](https://raw.githubusercontent.com/bernard357/pytest-agent-bdd/main/documentation/assets/demo.gif)

```gherkin
Feature: Customer support agent handles refunds
  Scenario: Process an authorized refund
    Given the agent input field "confirmed" is "yes"
    When I ask "Please refund order ORD-123"
    Then the agent should invoke the "process_refund" tool
    And the "process_refund" tool should be called with "amount" equal to "100"
    And the "check_refund_eligibility" tool should be invoked before the "process_refund" tool
```

When an assertion fails, the error shows the expectation, the agent output, the tool calls in order and a trace excerpt. There is no need to inspect Python objects.

```shell
$ pip install pytest-agent-bdd
```

## Your path through the documentation

1. [Getting started](getting-started-guide.md): a first passing test in under 10 minutes, no API key.
2. [Gherkin workbook](gherkin-workbook.md): Gherkin 101, and how pytest-bdd and this plugin bind scenarios to code.
3. [Writing a behavioral contract](contracting-guide.md): teach the agent steps one capability at a time.
4. [The puppet agent](puppet-workbook.md): a complete contract that runs against every supported framework.
5. [Use cases](use-cases-workbook.md): scenarios that answer common questions about testing agents.
6. [Python API](reference.md): the reference generated from docstrings.

### Pick your framework

Each workbook introduces the framework, explains how we instrument it and shows how to add pytest-agent-bdd to your project:

[LangGraph](langgraph-workbook.md) · [Pydantic AI](pydantic-ai-workbook.md) · [OpenAI Agents SDK](openai-agents-workbook.md) · [Strands Agents](strands-workbook.md) · [Pi](pi-workbook.md)

### Go deeper

- [Writing an adapter](adapters-guide.md) and [Writing a judge](judges-guide.md)
- [Validating a judge](judge-validation-guide.md) and [Recording and replaying runs](record-replay-guide.md)
- [From a Spec Kit spec](spec-kit-guide.md)
- [Why this project exists](pytest-agent-bdd-workbook.md) and [Architecture and design](pytest-agent-bdd-design.md)

::: info Status
Pre-alpha. The API is being designed in the open.
:::
