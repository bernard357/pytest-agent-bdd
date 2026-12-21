# Gherkin workbook

This page connects pytest-agent-bdd to Behavior-Driven Development (BDD), Gherkin, Cucumber and pytest-bdd. Part 1 is a short introduction for readers who have never written a Gherkin scenario. Part 2 is a curated reference of what pytest-bdd gives you and what pytest-agent-bdd adds on top. Readers who know Gherkin can go straight to [part 2](#part-2).

## Part 1: Gherkin 101 {#part-1}

### BDD in one paragraph {#bdd}

Behavior-Driven Development describes what a system must do in sentences that people of every role can read, and then runs those sentences as tests. The sentences are the specification, the test and the documentation at once. For an AI agent, the sentences say what the agent must do and must never do, for example "the agent asks for approval above 500 EUR".

### Feature, Scenario, Given, When, Then {#keywords}

Gherkin is the plain-text format of those sentences. A file ends with `.feature` and holds one `Feature`. A `Feature` holds scenarios. A `Scenario` is one example of behavior, written as steps:

- `Given` sets the scene.
- `When` does something.
- `Then` states what must be true afterwards.
- `And` and `But` continue the previous keyword.

```gherkin
Feature: Support agent

  Scenario: Answer a refund policy question
    Given the agent input field "locale" is "en"
    When I ask "Can I get a refund within 30 days?"
    Then the agent should respond successfully
    And the agent should invoke the "lookup_policy" tool
```

A step is a sentence. Its words after the keyword are matched against step definitions written in Python, so the same sentence always does the same thing.

### Background {#background}

A `Background` holds the steps that every scenario of the file repeats. It runs before each scenario.

```gherkin
Feature: Purchasing

  Background:
    Given the puppet world "happy"

  Scenario: The order is placed
    When I ask "Order 3 ergonomic chairs for the Paris office"
    Then the response should mention "PO-0001"
```

### Scenario Outline and Examples {#outline}

A `Scenario Outline` is a scenario with placeholders between angle brackets. The `Examples` table lists the values, and each row becomes one test.

```gherkin
Scenario Outline: A failure places no order
  Given the puppet world "<world>"
  When I ask "Order 3 ergonomic chairs for the Paris office"
  Then the agent should not invoke the "place_order" tool

  Examples:
    | world        |
    | out-of-stock |
    | over-budget  |
```

### Tags {#tags}

A tag is a word that starts with `@`, placed above a `Feature` or a `Scenario`. Tags select what runs. In pytest-bdd a tag becomes a pytest marker, so `pytest -m "not judge"` skips every scenario tagged `@judge`.

### Where Gherkin comes from {#cucumber}

Cucumber popularised the format. Its tools read `.feature` files and run step definitions in Ruby, Java, JavaScript and other languages. Gherkin itself is independent of the tool. pytest-bdd is the Python implementation that runs inside pytest, and pytest-agent-bdd builds on it.

For depth, read the official pages: [Gherkin reference](https://cucumber.io/docs/gherkin/reference/) and [Cucumber BDD introduction](https://cucumber.io/docs/bdd/).

## Part 2: pytest-bdd and pytest-agent-bdd {#part-2}

### Why Gherkin for agents {#why-now}

For deterministic code, a Gherkin scenario often duplicated a unit test that was faster to write, so Gherkin stayed a niche expertise. Agentic systems change both sides of that equation. The behavior of an agent cannot be pinned by a unit test: it is a trajectory of tool calls, with arguments and an order, across a variety of generations, and Gherkin describes exactly that, as examples observed from outside the agent. On the cost side, agents now draft feature files and scaffold step definitions, while a person keeps the part that matters: deciding which scenarios form the contract, and reviewing what the steps actually check. That is why this project starts from Gherkin rather than from another assertion library: the contract must be narrow, human-readable and independent of the harness. The [workbook](pytest-agent-bdd-workbook.md) gives the full motivation.

### How a scenario runs {#lifecycle}

pytest-bdd turns each scenario into a pytest test. Each step calls a Python function, and the functions share data through fixtures. pytest-agent-bdd provides the step functions and the fixtures for agents:

```mermaid
flowchart LR
    A[Gherkin step] --> B[pytest-bdd finds the step function]
    B --> C[Given steps fill the agent_input fixture]
    C --> D[When step calls the agent through its adapter]
    D --> E[AgentExecution: output, tool calls, trace]
    E --> F[Then steps call the assertions]
    F -->|expectation met| G[Test passes]
    F -->|expectation missed| H[AgentBehaviorError with the run summary]
```

### Binding feature files to tests {#scenarios}

A test module binds a folder of feature files with `scenarios()`. Every scenario of the folder becomes a test.

```python
# test_support.py
from pytest_bdd import scenarios

scenarios("features")
```

The path is relative to the test module. Bind one file with `scenarios("features/refund.feature")`. To bind a single scenario with a hand-written test, use the `scenario` decorator of pytest-bdd.

### Step functions and parsers {#parsers}

A step function is registered with `given`, `when` or `then`, and a parser extracts the values of the sentence. `parsers.parse` reads `{name}` placeholders and passes them as strings.

```python
from pytest_bdd import then, parsers


@then(parsers.parse('the answer should contain "{word}"'))
def then_contains(agent_execution, word):
    assert word in str(agent_execution.output).lower()
```

Other parsers are `parsers.re` for regular expressions and `parsers.cfparse` for typed placeholders such as `{count:d}`.

### Target fixtures {#target-fixtures}

A step can create a fixture for the next steps with `target_fixture`. Your own `When` steps that run the agent should use `target_fixture="agent_execution"`, so that the built-in `Then` steps find the run.

```python
from pytest_bdd import when


@when("I ask the agent in French", target_fixture="agent_execution")
def when_french(agent):
    return agent.run({"message": "Bonjour", "locale": "fr"})
```

### What pytest-agent-bdd adds {#what-it-adds}

- Built-in steps to run an agent and to check output, tools, order, errors, budgets and safety. Read [Getting started](getting-started-guide.md#built-in-fixtures-and-steps).
- Fixtures: `agent`, `agent_input`, `agent_execution`, `agent_result`, `agent_trace`, `tool_calls`, `agent_state`, `judges`. Read [Getting started](getting-started-guide.md#built-in-fixtures-and-steps).
- Adapters that connect a framework to the `agent` fixture. Read [Writing an adapter](adapters-guide.md).
- Judge steps and judge validation. Read [Writing a judge](judges-guide.md), [Validating a judge](judge-validation-guide.md).
- Record and replay of runs and verdicts. Read [Recording and replaying](record-replay-guide.md).
- Markers `agent_bdd` and `judge_validation`, plus the `judge` and `repeated` tags of the puppet contract. Read [Writing a behavioral contract](contracting-guide.md#tags).

Steps are examples first and a catalogue second: the [contracting guide](contracting-guide.md) shows each one inside a scenario.

For depth, read the [pytest-bdd documentation](https://pytest-bdd.readthedocs.io/).

## Next steps {#next}
- [Getting started](getting-started-guide.md) runs a first test in under 10 minutes.
- [Your first scenario](first-scenario-guide.md) takes a team from a critical journey to a reviewed scenario in CI.
- [Writing a behavioral contract](contracting-guide.md) teaches the steps one capability at a time.
