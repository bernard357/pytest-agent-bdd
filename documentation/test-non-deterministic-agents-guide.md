---
sidebar_label: Non-deterministic agents
---
# Handle agents that do not answer the same way twice

I want to check a behavior that a real model shows most of the time, not every time. One passing run proves little, and one failing run does not prove a regression.

__What you need to know.__ A scenario is a short test written in Gherkin, made of steps that start with Given, When or Then. A repeated-run step runs the agent several times and checks the share of runs that pass. See the [Gherkin workbook](gherkin-workbook.md) for the format and [Getting started](getting-started-guide.md) for a first test.

## The scenario

Run the same request several times, then state a pass rate.

<<< @/../examples/customer-support/features/refund.feature#pass-rate{gherkin}

`5 times` runs the agent five times with the same input. The Then steps judge the whole set.

`at least 4 of the runs should respond successfully`

- Meaning: an absolute count of runs that finished without an agent error

`at least 80% of the runs should invoke the "check_refund_eligibility" tool`

- Meaning: a share of runs that called the tool



A run where the agent itself failed counts as not passing. Choose the threshold from the risk of the behavior: a safety check deserves 100%, a style preference less.

In Python, `assert_pass_rate` does the same with any predicate on an execution. See the [Python API](reference.md).

## Run it



The example agent has no model, so every run is identical. The threshold matters once you plug in a real one.

## What a failure looks like

I removed the eligibility check from the agent. All five runs fail the second Then step.



The report starts with the rate that was expected and the rate that was observed. Every run is listed with its own tool calls, so you can tell a flaky agent (some runs fail) from a broken one (all runs fail).

## Next steps

- [Run offline in continuous integration](test-offline-ci-guide.md): replay recorded runs instead of calling the model on each pull request.
