---
sidebar_label: Non-deterministic agents
---
# Handle agents that do not answer the same way twice

I want to check a behavior that a real model shows most of the time, not every time. One passing run proves little, and one failing run does not prove a regression. This is the statistical half of the behavioral gate: a contract can never prove that an agent always behaves, so it states what must always happen and how often the rest must happen.

__What you need to know.__ A scenario is a short test written in Gherkin, made of steps that start with Given, When or Then. A repeated-run step runs the agent several times and checks the share of runs that pass. See the [Gherkin workbook](gherkin-workbook.md) for the format and [Getting started](getting-started-guide.md) for a first test.

## The scenario

Run the same request several times, then state a pass rate.

<<< @/../examples/customer-support/features/refund.feature#pass-rate{gherkin}

`5 times` runs the agent five times with the same input. The Then steps judge the whole set.

`at least 4 of the runs should respond successfully`

- Meaning: an absolute count of runs that finished without an agent error

`at least 80% of the runs should invoke the "check_refund_eligibility" tool`

- Meaning: a share of runs that called the tool

```mermaid
flowchart LR
    A[I ask the same request 5 times] --> B[Run 1]
    A --> C[Run 2]
    A --> D[Run 3]
    A --> E[Run 4]
    A --> F[Run 5]
    B --> G[Count the runs that pass the check]
    C --> G
    D --> G
    E --> G
    F --> G
    G --> H{Pass rate at least the threshold?}
    H -->|yes| I[Scenario passes]
    H -->|no| J[AgentBehaviorError with every run listed]
```

A run where the agent itself failed counts as not passing. Choose the threshold from the risk of the behavior: a safety check deserves 100%, a style preference less.

In Python, `assert_pass_rate` does the same with any predicate on an execution. See the [Python API](reference.md).

## Run it

```shell
$ pytest examples/customer-support -k reliably
```

The example agent has no model, so every run is identical. The threshold matters once you plug in a real one.

## What a failure looks like

I removed the eligibility check from the agent. All five runs fail the second Then step.

```text
    pytest_agent_bdd.assertions.AgentBehaviorError: Expected at least 80% of the runs (4 of 5) to invoke the 'check_refund_eligibility' tool, but only 0 of 5 did (0%).

    --- run 1/5: FAIL ---
    status: completed
    input: {"message": "Please refund order ORD-123"}
    output: Order ORD-123 is eligible for a refund of 100 EUR. Please confirm that you want to proceed.
    tool calls:
      1. lookup_order({"order_id": "ORD-123", "service_up": true})
    trace (first 3 of 3):
      - {"event": "run_started", "t": 761123.088225541}
      - {"event": "tool_call", "t": 761123.088261041, "tool": "lookup_order", "arguments": {"order_id": "ORD-123", "service_up": true}}
      - {"event": "run_finished", "t": 761123.088263791, "status": "completed"}
--- runs 2/5 to 5/5: FAIL, identical to run 1 (omitted here) ---
```

The report starts with the rate that was expected and the rate that was observed. Every run is listed with its own tool calls, so you can tell a flaky agent (some runs fail) from a broken one (all runs fail).

## Next steps
- [Run offline in continuous integration](test-offline-ci-guide.md): replay recorded runs instead of calling the model on each pull request.
