# Run the scenarios offline in continuous integration

I want my pull requests to run the agent scenarios with no API key, no cost and the same result every time.

## The scenario

Nothing in the Gherkin file tells replay from a live run. This scenario is replayed from a committed cassette.

<<< @/../examples/customer-support/features/refund.feature#replay{gherkin}

## Record once, replay on pull requests

```shell
$ pytest examples/customer-support --agent-record=new
$ pytest examples/customer-support --agent-replay
```

The first command runs the agent and saves each execution. The second command never calls the agent: it returns the saved executions, and the same steps judge them.

The cassettes are plain JSON files, one per scenario, committed next to the tests.

```text
examples/customer-support/cassettes/
└── customer-support-agent-handles-refunds/
    ├── explain-a-refused-refund-from-a-recorded-run.json
    ├── process-an-authorized-refund.json
    └── ...
```

A change of the agent shows up in the diff of the next `--agent-record=all`. [Recording and replaying runs](../guides/record-replay.md) documents every option, the cassette format and what is stored.

## What a failure looks like

I replayed the scenario on a copy of the example that has no cassettes.

```text
No cassette for this scenario at .../cassettes/customer-support-agent-handles-refunds/explain-a-refused-refund-from-a-recorded-run.json. Record it with: pytest cs/test_customer_support.py::test_explain_a_refused_refund_from_a_recorded_run --agent-record=new
```

The scenario fails and the agent is never called silently. Judges are not recorded: an LLM judge in a replayed scenario still calls its model.

## Next

- [Trust a judge](trusting-a-judge.md) before you use one to grade replayed answers.
