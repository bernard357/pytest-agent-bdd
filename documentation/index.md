# pytest-agent-bdd

__Test your AI agents like you test your software.__

Write behavioral acceptance tests for AI agents using Gherkin and pytest. Test outputs, tool calls, execution traces and custom evaluation criteria, and validate the judges you rely on.

__What you need to know.__ A scenario is a short test written in Gherkin, made of steps that start with Given, When or Then. An adapter connects your agent framework to those steps, and a judge scores an answer that a keyword cannot check. New to Gherkin? Start with the [Gherkin workbook](gherkin-workbook.md), then run [Getting started](getting-started.md).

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

## Where to go next

- [Getting started](getting-started.md): a first passing test in under 10 minutes, no API key.
- [Gherkin workbook](gherkin-workbook.md): Gherkin 101, and how pytest-bdd and this plugin bind scenarios to code.
- [Writing an adapter](guides/adapters.md): connect an agent framework.
- [Writing a judge](guides/judges.md): plug in your own evaluation logic.
- [Validating a judge](guides/judge-validation.md): measure a judge before you trust it.
- [Recording and replaying runs](guides/record-replay.md): run scenarios offline in CI from recorded executions.
- [Use cases](use-cases/index.md): scenarios that answer common questions about testing agents.
- [Reference](reference.md): the Python API, generated from docstrings.
- [Problem statement](problem-statement.md): why this project exists.



::: info Status
Pre-alpha. The API is being designed in the open. See the [roadmap](roadmap.md).
:::
