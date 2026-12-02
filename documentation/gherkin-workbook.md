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



A step is a sentence. Its words after the keyword are matched against step definitions written in Python, so the same sentence always does the same thing.

### Background {#background}

A `Background` holds the steps that every scenario of the file repeats. It runs before each scenario.



### Scenario Outline and Examples {#outline}

A `Scenario Outline` is a scenario with placeholders between angle brackets. The `Examples` table lists the values, and each row becomes one test.



### Tags {#tags}

A tag is a word that starts with `@`, placed above a `Feature` or a `Scenario`. Tags select what runs. In pytest-bdd a tag becomes a pytest marker, so `pytest -m "not judge"` skips every scenario tagged `@judge`.

### Where Gherkin comes from {#cucumber}

Cucumber popularised the format. Its tools read `.feature` files and run step definitions in Ruby, Java, JavaScript and other languages. Gherkin itself is independent of the tool. pytest-bdd is the Python implementation that runs inside pytest, and pytest-agent-bdd builds on it.

For depth, read the official pages: [Gherkin reference](https://cucumber.io/docs/gherkin/reference/) and [Cucumber BDD introduction](https://cucumber.io/docs/bdd/).

## Part 2: pytest-bdd and pytest-agent-bdd {#part-2}

### How a scenario runs {#lifecycle}

pytest-bdd turns each scenario into a pytest test. Each step calls a Python function, and the functions share data through fixtures. pytest-agent-bdd provides the step functions and the fixtures for agents:



### Binding feature files to tests {#scenarios}

A test module binds a folder of feature files with `scenarios()`. Every scenario of the folder becomes a test.



The path is relative to the test module. Bind one file with `scenarios("features/refund.feature")`. To bind a single scenario with a hand-written test, use the `scenario` decorator of pytest-bdd.

### Step functions and parsers {#parsers}

A step function is registered with `given`, `when` or `then`, and a parser extracts the values of the sentence. `parsers.parse` reads `{name}` placeholders and passes them as strings.



Other parsers are `parsers.re` for regular expressions and `parsers.cfparse` for typed placeholders such as `{count:d}`.

### Target fixtures {#target-fixtures}

A step can create a fixture for the next steps with `target_fixture`. Your own `When` steps that run the agent should use `target_fixture="agent_execution"`, so that the built-in `Then` steps find the run.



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
- [Writing a behavioral contract](contracting-guide.md) teaches the steps one capability at a time.
