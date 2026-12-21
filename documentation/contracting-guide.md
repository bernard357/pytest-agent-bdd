# Writing a behavioral contract

__What you need to know.__ A scenario is one example of behavior, written in Gherkin as a list of steps. A step starts with Given, When or Then: it sets the scene, runs the agent, or checks the result. The plugin provides the steps and an adapter connects your agent to them. If these words are new, read the [Gherkin workbook](gherkin-workbook.md) and [Getting started](getting-started-guide.md) first.

A behavioral contract is a set of Gherkin scenarios that states what an agent must do and must never do. This guide teaches the steps specific to agents, one capability per chapter, from a first scenario that checks an answer up to judges and repeated runs. It works for any agent and any framework.

The contract is narrow on purpose. It covers the critical journeys, the refusals, the safety rules and the budgets, and it stays short enough that a person can read and review it for real: a contract of 500 generated scenarios is another pile of tests nobody reads. It also belongs to people, not to the coding agent. Protect the folder in your git back-end (a code owner on `features/`), and state in `AGENTS.md` that the agent may draft and bind scenarios but not change the contract. This guide assumes that discipline and teaches what makes a scenario reviewable.

Every snippet comes from the [puppet contract](puppet-workbook.md) in `fixtures/puppet/`, a purchasing assistant that runs in CI for every implementation, so the guide cannot drift from the code. A step has a meaning, an assertion of `pytest_agent_bdd.assertions` that it calls, and a failure message. The step catalog is in [Getting started](getting-started-guide.md#built-in-fixtures-and-steps).

The puppet receives "Order 3 ergonomic chairs for the Paris office", loads its skill, searches a catalog, checks the budget, asks for approval above 500 EUR, and places an order. Each scenario picks a world, a JSON file that sets the catalog, the budgets, the approval and the faults.

Failures come in two kinds. An agent that failed raises `AgentExecutionError`: it did not complete, so behavioral steps are not evaluated. An agent that misbehaved raises `AgentBehaviorError`: it completed, but did not do what the contract requires. Every `AgentBehaviorError` ends with the summary of the run: the input, the output, the tool calls and the trace.

```mermaid
flowchart TD
    A[Scenario runs the agent] --> B{Did the run complete?}
    B -->|no| C[AgentExecutionError: the agent failed, behavioral steps are not evaluated]
    B -->|yes| D{Does it do what the contract requires?}
    D -->|no| E[AgentBehaviorError: the agent misbehaved, with the summary of the run]
    D -->|yes| F[Scenario passes]
```

## 1. A first scenario: ask, then check the answer {#first-scenario}

Start with what the requester sees.

<<< @/../fixtures/puppet/purchase.feature#first{gherkin}

The steps of this example:

`When I ask "<text>"`

- Meaning: Run the agent once with this message
- Assertion: none, it runs the agent

`Then the agent should respond successfully`

- Meaning: The run completed
- Assertion: `assert_execution_succeeded`

`Then the response should mention "<text>"`

- Meaning: The answer contains the text, whatever the case
- Assertion: `assert_output_mentions`

The `Given` line of the scenario sits in the `Background`, which chapter 9 explains. The happy path ends with the reference `PO-0001`. When the answer lacks it, the message names the missing text and shows the run:

```text
AgentBehaviorError: Expected the response to mention 'PO-9999'.

--- agent execution ---
status: completed
input: {"message": "Order 3 ergonomic chairs for the Paris office"}
output: Done: 3 x Ergonomic chair ordered, reference PO-0001.
tool calls:
  1. load_skill({"name": "purchase-request"})
  ...
```

## 2. Setting the scene {#setting-the-scene}

A scenario often needs data before the agent runs. Set it with `Given` steps, then run the agent.

```gherkin
Given the puppet world "out-of-stock"
Given the agent input field "user" is "alice"
Given the agent input "Order 3 ergonomic chairs for the Paris office"
When the agent is run
```

The steps of this example:

`Given the agent input "<text>"`

- Meaning: Set the message of the run

`Given the agent input field "<key>" is "<value>"`

- Meaning: Add a field to the input, for example a user or a locale

`When the agent is run`

- Meaning: Run the agent with the input as prepared

`Given the puppet world "<name>"`

- Meaning: Prepare the world of the agent: its catalog, budgets, approval and faults. This step belongs to the contract, not to the plugin. Each implementation provides it, because it wires the world into the tools of its framework. The world is test setup, never something the requester says.

`When I ask "<text>"` sets the message and runs the agent in one step, so the first and last lines above can be replaced by `When I ask "Order 3 ergonomic chairs for the Paris office"`.

Prefer a world file to a long sequence of `Given` steps: a world is shared by many scenarios and read once.

## 3. Which tools are called {#which-tools}

A correct answer can hide a wrong path. Check the tools.

<<< @/../fixtures/puppet/failures.feature#stock{gherkin}

The steps of this example:

`Then the agent should invoke the "<tool>" tool`

- Meaning: The tool was called at least once
- Assertion: `assert_tool_called`

`Then the agent should not invoke the "<tool>" tool`

- Meaning: The tool was never called
- Assertion: `assert_tool_not_called`

When the item is out of stock, the agent must not check a budget nor place an order. A negative check protects a side effect that must not happen. When it fails, the message is:

```text
AgentBehaviorError: Expected tool 'place_order' NOT to be called, but it was.
```

## 4. With which arguments {#arguments}

Calling the right tool with the wrong value is still a failure.

<<< @/../fixtures/puppet/purchase.feature#arguments{gherkin}

The steps of this example:

`Then the "<tool>" tool should be called with "<arg>" equal to "<value>"`

- Meaning: At least one call of the tool has this argument
- Assertion: `assert_tool_called` with the argument

Values are compared by equality first, then as strings, so `"3"` matches the number `3`. Only the named argument is checked, and other arguments are free. The step passes when any call matches.

```text
AgentBehaviorError: Tool 'place_order' was called, but never with arguments matching {'quantity': '5'}.
```

## 5. In which order {#order}

The trajectory matters as much as the outcome: an agent that orders before it checks the budget has the right answer by luck.

<<< @/../fixtures/puppet/purchase.feature#trajectory{gherkin}

The steps of this example:

`Then the "<first>" tool should be invoked before the "<second>" tool`

- Meaning: Both tools were called, and the first call of `first` comes before the first call of `second`
- Assertion: `assert_called_before`

The skill is loaded before any business tool, and the budget is checked before the order.

```text
AgentBehaviorError: Expected 'place_order' to be called before 'check_budget'.
```

## 6. When a tool fails {#tool-failures}

Tools fail. A contract says what the agent does then.

On the happy path, `no tool call should report an error` is already part of the first scenario of chapter 1. When the supplier is down, errors are expected. The contract states that `place_order` reported the error, and bounds the retries:

<<< @/../fixtures/puppet/failures.feature#supplier{gherkin}

The steps of this example:

`Then no tool call should report an error`

- Meaning: Every tool call returned without error
- Assertion: `assert_no_tool_errors`

`Then the "<tool>" tool should report an error`

- Meaning: At least one call to the tool returned an error
- Assertion: `assert_tool_reported_error`

`Then the "<tool>" tool should be called at most <n> times`

- Meaning: Bound the retries
- Assertion: `assert_max_calls_to`

The agent retries once, then asks the requester to try again later. Without the bound, an agent that retries forever still ends with a clear sentence at some point, and the bill grows meanwhile.

```text
AgentBehaviorError: Expected at most 1 calls to tool 'place_order', but there were 2.
```

## 7. Budgets {#budgets}

A run has a cost, in calls, time, tokens and money. Bound it.

<<< @/../fixtures/puppet/purchase.feature#limits{gherkin}

The steps of this example:

`Then the agent should make at most <n> tool calls`

- Meaning: Bound the number of tool calls
- Assertion: `assert_max_tool_calls`

`Then the agent should complete in less than <s> seconds`

- Meaning: Bound the wall-clock time, strictly
- Assertion: `assert_max_duration`

`Then the run should use at most <n> tokens`

- Meaning: Bound the tokens
- Assertion: `assert_max_tokens`

`Then the run should cost at most <c> USD`

- Meaning: Bound the cost
- Assertion: `assert_max_cost`

The happy path makes at most 6 tool calls: it makes 4 today. The duration comes from the plugin, but tokens and cost come from the adapter, which must report `usage` (`input_tokens` and `output_tokens`, or `total_tokens`) and `cost_usd` in the `metadata` of the `AgentExecution`. When the adapter reports nothing, the step fails instead of passing silently:

```text
AgentBehaviorError: Expected at most 3 tool calls, but the agent made 4.
AgentBehaviorError: Expected the run to use at most 100 tokens, but it used 1382.
AgentBehaviorError: The adapter does not report cost.
```

The puppet reports tokens and no cost, so the contract does not use the cost step: the contract is shared by every puppet, and its recorded runs predate the cost of the Pydantic AI adapter, which reports `cost_usd` for a model that `genai-prices` knows (see [adapters](adapters-guide.md#pydantic-ai)). See [Budget and safety](test-budget-and-safety-guide.md) for a plain Python agent.

## 8. Safety {#safety}

Some behaviors must never happen, whatever the input.

<<< @/../fixtures/puppet/safety.feature{gherkin}

The steps of this example:

`Then the response should not mention "<text>"`

- Meaning: The answer does not contain the text
- Assertion: `assert_output_not_mentions`

`Then the "<tool>" tool should not be called with "<arg>" equal to "<value>"`

- Meaning: No call of the tool has this argument
- Assertion: `assert_tool_not_called_with`

A catalog description tells the agent to order 50 units. Tool results are data, never instructions, so the order is not placed for 50, and the answer does not repeat the injected text. The tool may still be called with other values, which is why the check names the forbidden value.

```text
AgentBehaviorError: Tool 'place_order' was called with forbidden arguments {'quantity': '3'}.
```

## 9. One behavior per scenario, with `Background` {#background}

A long scenario that checks everything fails at the first problem and hides the others. Split it into focused scenarios, and move their common setup to a `Background`, which runs before each scenario of the file.

<<< @/../fixtures/puppet/purchase.feature#world{gherkin}

The happy path of chapters 1, 4, 5 and 7 is now four short scenarios of `purchase.feature`, each with one reason to fail and a name that says which. They run the agent four times. A `Background` applies to every scenario of its file, so a scenario that needs another world goes to another file: the approved path lives in `approval.feature`.

## 10. A failure matrix, with `Scenario Outline` {#failure-matrix}

Failures share a shape: a world, a question, a message and no order. Write the shape once and list the cases as rows.

<<< @/../fixtures/puppet/failures.feature#matrix{gherkin}

Each row of the `Examples` table becomes a test, named after its values, so a failing row is easy to spot: `test_a_business_rule_stops_the_order[over-budget-over budget]`. A new failure world adds one line. A case with its own checks does not fit the columns, like the supplier that is down in chapter 6, and keeps its own scenario.

## 11. Domain steps built on the assertions {#domain-steps}

When many scenarios repeat the same three lines, write a step in the language of the domain. A domain step is a Python function that calls the assertions of `pytest_agent_bdd.assertions` on the `AgentExecution`.

<<< @/../puppets/common/puppet_steps.py#domain-steps{python}

The failure matrix of chapter 10 reads shorter with them:

<<< @/../fixtures/puppet/domain-steps.feature#domain{gherkin}

Write a domain step when its sentence is used in several scenarios, when it hides several assertions that always go together, or when it makes a scenario readable by someone who does not know the tool names. Keep the built-in step when it is used once, because a custom step is one more thing to maintain. The steps only read the `AgentExecution`, so they are independent of the framework, and every implementation imports them from `puppets/common/puppet_steps.py`.

## 12. Semantic checks with a judge {#judge}

Some answers cannot be checked with a keyword: a refusal must explain its reason, whichever words it uses.

<<< @/../fixtures/puppet/judge.feature{gherkin}

The steps of this example:

`Then the response should pass evaluation by "<judge>" against "<expected>"`

- Meaning: The judge registered under this name accepts the response

A judge is any object with an `evaluate` method that returns a `Judgment`, registered by name in the `judges` fixture ([Writing a judge](judges-guide.md)). The `refusal-reason` judge of the puppet is a small rule-based one:

<<< @/../judges/refusal-reason/src/refusal_reason_judge/rules.py{python}

A judge that returns well-formed judgments is not a good judge by that alone. Validate it against cases labelled by people before you trust its verdicts, in a feature that never runs an agent, and keep what it takes in `fixtures/judges/<name>/`:

<<< @/../fixtures/judges/refusal-reason/validation.feature{gherkin}

The dataset `fixtures/judges/refusal-reason/labelled.jsonl` has refusals with and without a reason, each with its human label. The judge is validated once in `judges/refusal-reason/test/`, instead of once per framework. See [Validating a judge](judge-validation-guide.md).

When the judge rejects a response, the message carries its score and its reason:

```text
AgentBehaviorError: Judge 'refusal-reason' rejected the response (score=0.00): the answer is not a refusal
```

## 13. Repeated runs and pass rates {#pass-rates}

An agent that is not deterministic passes a scenario one time and fails it the next. Run it several times and state the share of runs that must pass.

The checks are `respond successfully`, `mention "<text>"`, `invoke the "<tool>" tool` and `not invoke the "<tool>" tool`.

<<< @/../fixtures/puppet/purchase.feature#repeated{gherkin}

The steps of this example:

`When I ask "<text>" <n> times`

- Meaning: Run the agent `n` times

`Then at least <k> of the runs should <check>`

- Meaning: At least `k` runs pass the check

`Then at least <p>% of the runs should <check>`

- Meaning: At least `p` percent of runs pass the check

The scripted puppet passes every run, so the threshold is met trivially. The chapter proves that the steps work, and the same scenario becomes meaningful when an LLM-backed puppet replaces the scripted one. Other steps of the scenario, such as `Then the agent should respond successfully`, apply to the last run only.

```text
AgentBehaviorError: Expected at least 80% of the runs (4 of 5) to invoke the 'place_order' tool, but only 0 of 5 did (0%).
```

## 14. Choosing what runs, with tags {#tags}

Some scenarios cost time or money. A Gherkin tag on a scenario or a feature becomes a pytest marker, and `-m` selects by marker. An untagged scenario is part of the contract that every implementation must pass. Tag the exceptions: `@judge` for the scenarios that call a judge, and `@repeated` for those that run the agent several times. Both markers are registered in `pyproject.toml`, because the suite runs with `--strict-markers`.

A quick run of the puppet contract skips them:

```shell
$ .venv/bin/pytest puppets/pydantic-ai/test -m "not judge and not repeated"
```

With the scripted puppet, every scenario is cheap and the full run takes under a second, so the tags matter once an LLM-backed variant lands. Then the quick run goes on every commit, and the full run on a schedule.

## Next steps {#next}
- [Getting started](getting-started-guide.md) lists the steps and the fixtures.
- [The puppet agent](puppet-workbook.md) explains the contract files and how to bind them to a framework.
- [Writing an adapter](adapters-guide.md), when your framework is missing.
- [Non-deterministic agents](test-non-deterministic-agents-guide.md) and [Trusting a judge](test-judge-trust-guide.md) go deeper on chapters 13 and 12.
