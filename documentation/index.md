---
description: Human-owned behavioral contracts for AI agents in Gherkin, run by pytest in CI. Assert on outputs, tool calls, traces and judges, whatever the agent framework.
layout: home
title: pytest-agent-bdd

hero:
  name: pytest-agent-bdd
  text: Specs constrain generation. Scenarios verify behavior.
  tagline: 'Write a narrow, human-owned Gherkin contract, run it in pytest, and check what your agent actually does: tool calls, order, budgets, pass rates and judged answers, independently of its framework.'
  image:
    src: /illustrations/hero-square.png
    alt: A robot stacks tool blocks labeled search, email and calendar in front of a red-roofed blue house, while another robot checks off a Given / When / Then checklist.
    width: 380
  actions:
    - theme: brand
      text: Get started in 10 minutes
      link: /getting-started-guide
    - theme: alt
      text: Gherkin workbook
      link: /gherkin-workbook

features:
  - title: A gate outside the loop
    details: The contract is short enough to review for real, and the coding agent does not own it. Keep the feature folder behind a code owner.
  - title: Checked before production
    details: Ordinary pytest in your pipeline, blocking the merge on tool order, refusals, budgets and pass rates, with recorded runs replayed offline in CI.
  - title: One contract, any harness
    details: An adapter normalizes each run into an AgentExecution, so the same scenarios hold for LangGraph, Pydantic AI, the OpenAI Agents SDK, Strands Agents, Pi or a plain Python callable.
---

## Why

A spec constrains what an agent generates; it does not verify the behavior of the agent it
produced. When the same spec yields the code and the tests, a gap in the spec passes through
both. An efficient gate is therefore behavioral, runs in CI before release, stays narrow and
human-owned, and is independent of the agent harness. Gherkin is the practical way to write
that contract, and this plugin runs it for agents. Read the full argument in [why this project
exists](pytest-agent-bdd-workbook).

## Get started

Install the package, describe the behavior, bind your agent with a one-line fixture, and run it:

::: code-group

```shell [Install]
$ pip install pytest-agent-bdd
```

```gherkin [refund.feature]
Feature: Customer support agent handles refunds
  Scenario: Process an authorized refund
    Given the agent input field "confirmed" is "yes"
    When I ask "Please refund order ORD-123"
    Then the agent should invoke the "process_refund" tool
    And the "process_refund" tool should be called with "amount" equal to "100"
    And the "check_refund_eligibility" tool should be invoked before the "process_refund" tool
```

```python [conftest.py]
import pytest
from pytest_agent_bdd import CallableAdapter


@pytest.fixture
def agent():
    return CallableAdapter(my_agent)  # any agent(input, tools)
```

```shell [Run]
$ pytest -k authorized
1 passed in 0.01s
```

:::

When an assertion fails, the error shows the expectation, the agent output, the tool calls in order and a trace excerpt. There is no need to inspect Python objects.

## Pick your path

- __Start from a journey.__ Specs and skills steer your agent; a curated Gherkin contract, run by pytest in CI, checks what it actually does, and no prior Gherkin practice is needed. [Your first scenario](first-scenario-guide) takes a team from a critical journey to a reviewed scenario in CI.
- __Try it.__ Run [Getting started](getting-started-guide) for a first passing test in under 10 minutes, no API key. New to Gherkin? Read the [Gherkin workbook](gherkin-workbook).
- __Understand it.__ Teach the agent steps one capability at a time with [Writing a behavioral contract](contracting-guide), then study a complete contract in [The puppet agent](puppet-workbook).
- __Wire your framework.__ Introduce your agent through a workbook for [LangGraph](langgraph-workbook), [Pydantic AI](pydantic-ai-workbook), [OpenAI Agents SDK](openai-agents-workbook), [Strands Agents](strands-workbook) or [Pi](pi-workbook).
- __Handle the hard cases.__ Check [repeated runs and pass rates](test-non-deterministic-agents-guide), [budget and safety limits](test-budget-and-safety-guide), [offline CI from recorded runs](test-offline-ci-guide) and [trusting a judge](test-judge-trust-guide), or browse all [use cases](use-cases-workbook).
- __Go deeper.__ [Write an adapter](adapters-guide), [write a judge](judges-guide) and [validate it](judge-validation-guide), [record and replay runs](record-replay-guide), or start from [a Spec Kit spec](spec-kit-guide).
- __See why.__ Read [why this project exists](pytest-agent-bdd-workbook) and its [architecture and design decisions](pytest-agent-bdd-design), or consult the [Python API](reference).

::: info Status
Pre-alpha. The API is being designed in the open.
:::
