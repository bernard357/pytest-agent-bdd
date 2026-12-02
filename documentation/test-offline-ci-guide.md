---
sidebar_label: Offline CI
---
# Run the scenarios offline in continuous integration

I want my pull requests to run the agent scenarios with no API key, no cost and the same result every time.

__What you need to know.__ A scenario is a short test written in Gherkin, made of steps that start with Given, When or Then. Recording saves the runs of the agent, and replay serves them back with no model, so the same scenarios run in continuous integration. See the [Gherkin workbook](gherkin-workbook.md) for the format and [Getting started](getting-started-guide.md) for a first test.

## The scenario

Nothing in the Gherkin file tells replay from a live run. This scenario is replayed from a committed cassette.

<<< @/../examples/customer-support/features/refund.feature#replay{gherkin}

## Record once, replay on pull requests

```shell
$ pytest examples/customer-support --agent-record
$ pytest examples/customer-support --agent-replay
```

The first command runs the agent and saves each execution, and each verdict of a judge. The second command never calls the agent or a judge: it returns the saved executions and verdicts, and the same steps check them. `--agent-replay-runs` replays the executions only, which is what you want to try another judge on recorded answers.

The cassettes are plain JSON files, one per scenario or per row of a `Scenario Outline`, committed next to the tests.

```text
examples/customer-support/cassettes/
└── customer-support-agent-handles-refunds/
    ├── explain-a-refused-refund-from-a-recorded-run.json
    ├── process-an-authorized-refund.json
    └── ...
```

A change of the agent shows up in the diff of the next `--agent-record=all`. [Recording and replaying runs](record-replay-guide.md) documents every option, the cassette format and what is stored.

## What a failure looks like

I replayed the scenario on a copy of the example that has no cassettes.

```text
No cassette for this scenario at .../cassettes/customer-support-agent-handles-refunds/explain-a-refused-refund-from-a-recorded-run.json. Record it with: pytest cs/test_customer_support.py::test_explain_a_refused_refund_from_a_recorded_run --agent-record
```

The scenario fails, and neither the agent nor a judge is called silently. A recorded cassette adds how it was recorded, from its `metadata` block.

## Next steps
- [Trust a judge](test-judge-trust-guide.md) before you use one to grade replayed answers.
